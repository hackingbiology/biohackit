# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Substances, compound codes and names of the catalog entries (E01, design 4).

Four steps, each repeatable: `link_entries` gives each substance entry its Substance and
its names, `apply_name_rule` decides which names resolve without a reviewer,
`apply_code_rule` writes a PubChem CID only where the names of an entry agree, and
`apply_marker_rule` links a marker row to the biomarker whose reviewed name it is. What
Wikidata gives for a CID is in compounds.py. Nothing here uses the network.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from django.db import transaction
from django.db.models import Count, QuerySet
from django.utils import timezone

from substances.models import (
    AcceptedBy,
    CodeSystem,
    Substance,
    SubstanceCode,
    SubstanceSynonym,
    normalise_name,
)
from substances.services import NAME_MAX, SOURCE_MAX, add_code
from substances.synonyms import accept_by_rule, withdraw_rule
from terminology.models import BiomarkerSynonym

from .compounds import confirmed_names
from .models import (
    EVIPEDIA_KEY,
    CompoundAnswer,
    CompoundOutcome,
    CompoundResult,
    Entry,
    EntryName,
    EntryState,
    FailedLookup,
    Kind,
    MarkerRow,
)
from .pubchem import LOOKUP_URL, address

# The names Evipedia gives are taken as English (Q2670).
LANGUAGE = "en"


@dataclass
class LinkReport:
    created: int = 0
    reused: int = 0
    names: int = 0
    # Names that do not fit a synonym: reported, never cut.
    too_long: list[str] = field(default_factory=list)


def substance_entries() -> QuerySet[Entry]:
    """Live substance entries; `names` holds the main name first (EntryName.Meta)."""
    return (
        Entry.objects.filter(
            kind=Kind.SUBSTANCE, state=EntryState.LIVE, current_version__isnull=False
        )
        .select_related("current_version", "substance")
        .prefetch_related("names")
    )


def linked_substances() -> dict[str, int]:
    """The substance of each live Evipedia entry that has one, by slug."""
    rows = Entry.objects.filter(
        source__key=EVIPEDIA_KEY, state=EntryState.LIVE, substance__isnull=False
    )
    return dict(rows.values_list("slug", "substance_id"))


def _shared_names() -> set[str]:
    """Names held by more than one entry, of any kind and state."""
    return set(
        EntryName.objects.order_by()
        .values("normalised_name")
        .annotate(holders=Count("entry", distinct=True))
        .filter(holders__gt=1)
        .values_list("normalised_name", flat=True)
    )


def _free_substance(entry: Entry, url: str, shared: set[str]) -> Substance | None:
    """A substance no entry holds: the one this review named before, else the only one
    with the same name, if that name can mean nothing else (Q2671)."""
    free = Substance.objects.filter(catalog_entries__isnull=True)
    known = list(free.filter(synonyms__source=url).distinct()[:2])
    if len(known) == 1:
        return known[0]
    main = entry.names.all()[0]
    if main.ambiguous or main.normalised_name in shared:
        return None
    same = [s for s in free if normalise_name(s.name) == main.normalised_name]
    return same[0] if len(same) == 1 else None


def _add_names(
    entry: Entry, substance: Substance, url: str, report: LinkReport
) -> None:
    held = set(
        substance.synonyms.filter(language=LANGUAGE).values_list(
            "normalised_name", flat=True
        )
    )
    for name in entry.names.all():
        if max(len(name.name), len(name.normalised_name)) > NAME_MAX:
            report.too_long.append(f"{entry.slug}: {name.name}")
        elif name.normalised_name not in held:
            SubstanceSynonym.objects.create(
                substance=substance,
                name=name.name,
                normalised_name=name.normalised_name,
                language=LANGUAGE,
                source=url,
            )
            report.names += 1


@transaction.atomic
def link_entries() -> LinkReport:
    report = LinkReport()
    shared = _shared_names()
    for entry in substance_entries():
        assert entry.current_version is not None  # filtered above
        url = entry.current_version.url
        substance = entry.substance
        if substance is None:
            substance = _free_substance(entry, url, shared)
            if substance is None:
                substance = Substance.objects.create(name=entry.name)
                report.created += 1
            else:
                report.reused += 1
            entry.substance = substance
            entry.save(update_fields=["substance"])
        _add_names(entry, substance, url, report)
    return report


def _name_sources() -> dict[tuple[int, str], list[str]]:
    """The names the rule accepts, by substance, with the addresses it relies on: the
    main name of an entry (the review), and any name of it that Wikidata gives for the
    same compound (the review and the item). Never a shared or ambiguous name."""
    shared = _shared_names()
    confirmed = confirmed_names()
    rows = EntryName.objects.filter(
        ambiguous=False, entry__substance__isnull=False
    ).values_list(
        "entry__substance_id",
        "normalised_name",
        "is_main",
        "entry__current_version__url",
    )
    allowed: dict[tuple[int, str], list[str]] = {}
    for pk, name, is_main, url in rows:
        item = confirmed.get((pk, name))
        if name not in shared and (is_main or item):
            allowed[pk, name] = [url, item] if item else [url]
    return allowed


@transaction.atomic
def apply_name_rule() -> tuple[int, int]:
    """Accept the names of `_name_sources`; take the acceptance back where that ended. A
    synonym in another language than the review needs both sources."""
    allowed = _name_sources()
    accepted = withdrawn = 0
    for synonym in SubstanceSynonym.objects.all():
        sources = allowed.get((synonym.substance_id, synonym.normalised_name), [])
        if synonym.language != LANGUAGE and len(sources) < 2:
            sources = []
        if sources and synonym.accepted_sources != sources:
            accepted += not synonym.accepted_by
            accept_by_rule(synonym, sources)
        elif not sources and synonym.accepted_by == AcceptedBy.RULE:
            withdraw_rule(synonym)
            withdrawn += 1
    return accepted, withdrawn


def names_to_ask() -> tuple[dict[str, str], list[str]]:
    """Names without a stored answer (normalised -> as written), and those whose address
    would not fit the source of a code. Names that failed before come last, the one tried
    longest ago first, so that they never keep the others waiting."""
    known = set(CompoundAnswer.objects.values_list("normalised_name", flat=True))
    ask: dict[str, str] = {}
    too_long: list[str] = []
    for entry in substance_entries():
        for name in entry.names.all():
            if name.normalised_name in known or name.normalised_name in ask:
                continue
            if len(address(name.name)) > SOURCE_MAX:
                too_long.append(f"{entry.slug}: {name.name}")
            else:
                ask[name.normalised_name] = name.name
    failed = FailedLookup.objects.order_by("tried_at", "id")
    for key in failed.values_list("normalised_name", flat=True):
        if key in ask:
            ask[key] = ask.pop(key)  # to the end
    return ask, too_long


@transaction.atomic
def store_answer(name: str, cids: list[int], fetched_on: date) -> None:
    key = normalise_name(name)
    CompoundAnswer.objects.create(
        normalised_name=key,
        asked_as=name,
        cids=cids,
        url=address(name),
        fetched_on=fetched_on,
    )
    FailedLookup.objects.filter(normalised_name=key).delete()


def store_failure(name: str, reason: str) -> None:
    FailedLookup.objects.update_or_create(
        normalised_name=normalise_name(name),
        defaults={"reason": reason, "tried_at": timezone.now()},
    )


def agreement(
    main: Iterable[int], others: Iterable[Iterable[int]]
) -> tuple[CompoundOutcome, int | None]:
    """The rule of design 4: the main name gives exactly one compound, at least one other
    name gives the same one, and no other name gives a different one."""
    of_main = set(main)
    of_others = [found for other in others if (found := set(other))]
    if not of_main and not of_others:
        return CompoundOutcome.NO_COMPOUND, None
    if not of_main:
        return CompoundOutcome.MAIN_NAME_NOT_FOUND, None
    if len(of_main) > 1:
        return CompoundOutcome.MAIN_NAME_SEVERAL, None
    if not of_others:
        return CompoundOutcome.ONLY_MAIN_NAME, None
    if any(found != of_main for found in of_others):
        return CompoundOutcome.NAMES_DISAGREE, None
    return CompoundOutcome.AGREED, of_main.pop()


def _compound_codes(substance_id: int) -> QuerySet[SubstanceCode]:
    return SubstanceCode.objects.filter(
        substance_id=substance_id, system=CodeSystem.PUBCHEM_CID
    )


def _write_code(
    substance: Substance,
    cid: int | None,
    result: CompoundResult,
    answer: CompoundAnswer,
) -> bool:
    """Leave the substance with this CID, or with none from this rule. False, and nothing
    added, when it holds another CID that this rule did not write. `result.written_cid`
    follows the rule's own code until that code is deleted or changed by staff."""
    codes = _compound_codes(substance.pk)
    if result.written_cid is not None:
        own = codes.filter(code=str(result.written_cid), source__startswith=LOOKUP_URL)
        if result.written_cid != cid:
            own.delete()
        if not own.exists():
            result.written_cid = None
    held = set(codes.values_list("code", flat=True))
    if cid is None or held == {str(cid)}:
        return True
    if held:
        return False
    data: dict[str, Any] = {
        "system": CodeSystem.PUBCHEM_CID,
        "code": str(cid),
        "source": answer.url,
        "fetched_on": answer.fetched_on.isoformat(),
    }
    add_code(substance, data)
    result.written_cid = cid
    return True


@transaction.atomic
def apply_code_rule() -> int:
    """Apply the rule to each entry whose names were all answered; return how many wait."""
    answers = {a.normalised_name: a for a in CompoundAnswer.objects.all()}
    results = {r.entry_id: r for r in CompoundResult.objects.all()}
    incomplete = 0
    for entry in substance_entries():
        names = list(entry.names.all())
        if entry.substance is None or any(
            n.normalised_name not in answers for n in names
        ):
            incomplete += 1
            continue
        main, *others = (answers[n.normalised_name] for n in names)
        outcome, cid = agreement(main.cids, [a.cids for a in others])
        result = results.get(entry.pk) or CompoundResult(entry=entry)
        before = (result.outcome, result.cid, result.written_cid, result.found)
        fits = _write_code(entry.substance, cid, result, main)
        if outcome == CompoundOutcome.NO_COMPOUND:
            # a code left here was typed by staff, and PubChem knows none of the names
            fits = not _compound_codes(entry.substance.pk).exists()
        if not fits:
            outcome, cid = CompoundOutcome.STORED_CODE_DIFFERS, None
        found = [
            {"name": n.name, "cids": answers[n.normalised_name].cids} for n in names
        ]
        if before != (outcome, cid, result.written_cid, found):
            result.outcome, result.cid, result.found = outcome, cid, found
            result.checked_on = timezone.now().date()
            result.save()
    return incomplete


@dataclass(frozen=True)
class MarkerCounts:
    """Marker rows of the current versions of live entries."""

    linked: int
    as_written: int

    def __str__(self) -> str:
        return (
            f"marker rows linked to a biomarker: {self.linked}, "
            f"as written: {self.as_written}"
        )


def _biomarker_names() -> dict[str, int]:
    """The reviewed names that belong to exactly one biomarker, with its id."""
    holders: dict[str, set[int]] = {}
    reviewed = BiomarkerSynonym.objects.filter(reviewed_at__isnull=False)
    for name, biomarker in reviewed.values_list("normalised_name", "biomarker_id"):
        holders.setdefault(name, set()).add(biomarker)
    return {name: ids.pop() for name, ids in holders.items() if len(ids) == 1}


@transaction.atomic
def apply_marker_rule() -> MarkerCounts:
    """Link each marker row, of any version, whose whole text is one of these names; take
    back a link that no longer holds. The text of the row is never touched."""
    names = _biomarker_names()
    changed = []
    for row in MarkerRow.objects.only("normalised_marker", "biomarker"):
        biomarker_id = names.get(row.normalised_marker)
        if row.biomarker_id != biomarker_id:
            row.biomarker_id = biomarker_id
            changed.append(row)
    MarkerRow.objects.bulk_update(changed, ["biomarker"], batch_size=500)
    shown = MarkerRow.objects.filter(
        version__in=Entry.objects.filter(state=EntryState.LIVE).values(
            "current_version"
        )
    )
    linked = shown.filter(biomarker__isnull=False).count()
    return MarkerCounts(linked, shown.count() - linked)


def no_single_compound(entry: Entry) -> bool:
    """True only when every name the entry has now was looked up, none was found, and its
    substance holds no compound code, also one typed after the last run."""
    result = CompoundResult.objects.filter(
        entry=entry, outcome=CompoundOutcome.NO_COMPOUND
    ).first()
    if entry.substance_id is None or result is None:
        return False
    if _compound_codes(entry.substance_id).exists():
        return False
    asked = {normalise_name(row["name"]) for row in result.found}
    return asked == {n.normalised_name for n in entry.names.all()}

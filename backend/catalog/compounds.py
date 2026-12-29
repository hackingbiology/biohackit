# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What Wikidata gives for the CID a substance holds (E01, design 4): UNII, ATC, names in
Italian and Chinese, and the names it confirms. Always from stored answers, never from
the network, and only when exactly one item holds the CID and holds no other."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date

from django.db import transaction
from django.utils import timezone

from substances.models import (
    CodeSystem,
    Substance,
    SubstanceCode,
    SubstanceSynonym,
    normalise_name,
)
from substances.services import CODE_MAX, NAME_MAX, add_code

from .models import (
    CompoundAnswer,
    Entry,
    EntryState,
    FailedCompoundLookup,
    WikidataAnswer,
    WikidataRow,
)
from .wikidata import CHINESE, CID_FORMAT, Item, item_url

CODE_SYSTEMS = (CodeSystem.UNII, CodeSystem.ATC)


@dataclass
class WikidataReport:
    codes: int = 0
    names: int = 0
    withdrawn: int = 0
    # CIDs without exactly one item that holds only them; no item at all is not listed.
    unclear: list[str] = field(default_factory=list)
    # Names and codes that do not fit: reported, never cut.
    too_long: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Fact:
    """One code (kind = system) or name (kind = language) of an item."""

    kind: str
    text: str
    source: str
    fetched_on: date

    @property
    def key(self) -> tuple[str, str]:
        return _key(self.kind, self.text)


def _key(kind: str, text: str) -> tuple[str, str]:
    return kind, text if kind in CODE_SYSTEMS else normalise_name(text)


def held_cids() -> dict[int, int]:
    """Substance -> its CID, typed by staff or written by the rule. A substance with two
    CIDs is left out: nothing says which one is meant."""
    codes: dict[int, list[str]] = {}
    rows = SubstanceCode.objects.filter(system=CodeSystem.PUBCHEM_CID)
    for pk, code in rows.values_list("substance_id", "code"):
        codes.setdefault(pk, []).append(code)
    return {
        pk: int(found[0])
        for pk, found in codes.items()
        if len(found) == 1 and CID_FORMAT.fullmatch(found[0])
    }


def _linked(**conditions: str) -> set[int]:
    entries = Entry.objects.filter(substance__isnull=False, **conditions)
    return set(entries.values_list("substance_id", flat=True))


def cids_to_ask() -> list[int]:
    """CIDs of live entries without a stored answer; those that failed before come last,
    the one tried longest ago first."""
    held = held_cids()
    ask = {held[pk] for pk in _linked(state=EntryState.LIVE) if pk in held}
    ask -= set(WikidataAnswer.objects.values_list("cid", flat=True))
    failed = FailedCompoundLookup.objects.filter(cid__in=ask).order_by("tried_at", "id")
    later = list(failed.values_list("cid", flat=True))
    return sorted(ask.difference(later)) + later


@transaction.atomic
def store_answer(cid: int, items: list[Item], fetched_on: date) -> None:
    WikidataAnswer.objects.create(cid=cid, items=items, fetched_on=fetched_on)
    FailedCompoundLookup.objects.filter(cid=cid).delete()


def store_failure(cid: int, reason: str) -> None:
    FailedCompoundLookup.objects.update_or_create(
        cid=cid, defaults={"reason": reason, "tried_at": timezone.now()}
    )


def clear_item(answer: WikidataAnswer) -> Item | None:
    if len(answer.items) != 1 or answer.items[0]["cids"] != [answer.cid]:
        return None
    item: Item = answer.items[0]
    return item


def confirmed_names() -> dict[tuple[int, str], str]:
    """(substance, normalised name) -> address of the item that gives this name for the
    CID of the substance. Left out: a name Wikidata gives for another compound of the
    catalog too, and a name PubChem was not asked or leads elsewhere."""
    held = held_cids()
    held = {pk: held[pk] for pk in _linked() if pk in held}
    answers = {
        a.cid: a for a in WikidataAnswer.objects.filter(cid__in=set(held.values()))
    }
    given: dict[str, set[int]] = {}
    for cid, answer in answers.items():
        for item in answer.items:
            for name in item["names"]:
                given.setdefault(normalise_name(name["name"]), set()).add(cid)
    found = dict(CompoundAnswer.objects.values_list("normalised_name", "cids"))
    confirmed: dict[tuple[int, str], str] = {}
    for pk, cid in held.items():
        clear = clear_item(answers[cid]) if cid in answers else None
        for row in clear["names"] if clear else []:
            name = normalise_name(row["name"])
            if clear and given[name] == {cid} and found.get(name) in ([], [cid]):
                confirmed[pk, name] = item_url(clear)
    return confirmed


def _names(item: Item) -> Iterator[tuple[str, str]]:
    """Italian and Chinese names, each once: a name that several Chinese variants share
    is kept under the first tag, "zh" before the others."""
    seen: set[tuple[bool, str]] = set()
    for row in item["names"]:
        language, name = row["language"], row["name"]
        chinese = language in CHINESE
        if not chinese and language != "it":
            continue
        if (chinese, normalise_name(name)) not in seen:
            seen.add((chinese, normalise_name(name)))
            yield language, name


def _facts(answer: WikidataAnswer, report: WikidataReport) -> list[Fact]:
    item = clear_item(answer)
    if item is None:
        if answer.items:
            items = ", ".join(row["item"] for row in answer.items)
            report.unclear.append(f"{answer.cid}: {items}")
        return []
    rows: list[tuple[str, str]] = [(CodeSystem.ATC, code) for code in item["atc"]]
    if len(item["unii"]) == 1:
        rows.append((CodeSystem.UNII, item["unii"][0]))
    elif item["unii"]:
        report.unclear.append(f"{answer.cid}: {item['item']}, several UNII")
    rows += _names(item)
    facts = []
    for kind, text in rows:
        limit = CODE_MAX if kind in CODE_SYSTEMS else NAME_MAX
        if max(len(text), len(normalise_name(text))) > limit:
            report.too_long.append(f"{answer.cid}: {text}")
        else:
            facts.append(Fact(kind, text, item_url(item), answer.fetched_on))
    return facts


def _written_to() -> set[int]:
    rows = WikidataRow.objects.values_list(
        "code__substance_id", "synonym__substance_id"
    )
    return {code or synonym for code, synonym in rows}


def _as_written(row: WikidataRow) -> bool:
    now = (
        (row.code.system, row.code.code, row.code.source)
        if row.code
        else (row.synonym.language, row.synonym.name, row.synonym.source)
        if row.synonym
        else None
    )
    return now == (row.kind, row.text, row.source)


def _withdraw(wanted: dict[int, dict[tuple[str, str], Fact]]) -> int:
    """Remove what the rule wrote and its CID no longer gives. A row that staff changed,
    and a name that a person approved, stay and are no longer the rule's."""
    withdrawn = 0
    for row in WikidataRow.objects.select_related("code", "synonym"):
        target = row.code or row.synonym
        assert target is not None  # constraint of the table
        fact = wanted.get(target.substance_id, {}).get(_key(row.kind, row.text))
        if not _as_written(row):
            row.delete()
        elif fact and (fact.text, fact.source) == (row.text, row.source):
            continue
        elif row.synonym and row.synonym.reviewed_at:
            row.delete()
        else:
            target.delete()  # and its row with it
            withdrawn += 1
    return withdrawn


def _write(substance: Substance, fact: Fact) -> None:
    row = WikidataRow(kind=fact.kind, text=fact.text, source=fact.source)
    if fact.kind in CODE_SYSTEMS:
        row.code = add_code(
            substance,
            {
                "system": fact.kind,
                "code": fact.text,
                "source": fact.source,
                "fetched_on": fact.fetched_on.isoformat(),
            },
        )
    else:
        row.synonym = SubstanceSynonym.objects.create(
            substance=substance,
            name=fact.text,
            normalised_name=normalise_name(fact.text),
            language=fact.kind,
            source=fact.source,
        )
    row.save()


@transaction.atomic
def apply_wikidata() -> WikidataReport:
    """Leave each substance of the catalog with the codes and names its CID gives. Where
    staff typed a code of a system, nothing of that system is added."""
    report = WikidataReport()
    linked = _linked()
    # A substance whose entry left it keeps what it has as long as it has its CID.
    ruled = linked | _written_to()
    held = {pk: cid for pk, cid in held_cids().items() if pk in ruled}
    answers = {a.cid: a for a in WikidataAnswer.objects.all()}
    facts = {
        cid: _facts(answers[cid], report)
        for cid in sorted(set(held.values()))
        if cid in answers
    }
    wanted = {
        pk: {fact.key: fact for fact in facts.get(cid, [])} for pk, cid in held.items()
    }
    report.withdrawn = _withdraw(wanted)

    ours = set(WikidataRow.objects.values_list("code_id", flat=True))
    present: set[tuple[int, str, str]] = set()
    by_staff: set[tuple[int, str]] = set()
    for pk, substance_id, system, code in SubstanceCode.objects.values_list(
        "pk", "substance_id", "system", "code"
    ):
        present.add((substance_id, system, code))
        if pk not in ours:
            by_staff.add((substance_id, system))
    present.update(
        SubstanceSynonym.objects.values_list(
            "substance_id", "language", "normalised_name"
        )
    )
    for substance in Substance.objects.filter(pk__in=linked):
        for key, fact in wanted.get(substance.pk, {}).items():
            if (substance.pk, *key) in present or (substance.pk, fact.kind) in by_staff:
                continue
            _write(substance, fact)
            if fact.kind in CODE_SYSTEMS:
                report.codes += 1
            else:
                report.names += 1
    return report

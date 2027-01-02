# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The stored rows from which a plan is computed (M05 b3 part 2), read for one owner and
one day with a fixed number of queries.

A rule or a preparation is read only when it is in use. A contested rule gives its
identity and the text of its review (Q3627). The value of a result is never read."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Any, cast

from django.db.models import Q

from accounts.models import Sex, User
from core.models import Biomarker, LabResult
from dashboards.subject import subject_at
from protocols.models import Protocol
from protocols.timeline import version_on
from substances.models import ProductIngredient
from substances.models import Substance as SubstanceRow

from .inputs import (
    Analyte,
    AppliesTo,
    Catalog,
    ContestedRule,
    DueInputs,
    Person,
    PlanInputs,
    ProtocolHistory,
    Result,
    Review,
    Rule,
    Source,
    Substance,
    protocol_in_effect,
)
from .models import (
    PlannerSetting,
    PlanningRow,
    PreparationKind,
    PreparationRequirement,
    SafetyRule,
)

type Snapshot = dict[str, Any]


@dataclass(frozen=True)
class StoredInputs:
    """What the two engines take, and the present title of each protocol (Q3722)."""

    plan: PlanInputs
    due: DueInputs
    titles: Mapping[int, str]


@dataclass(frozen=True)
class Requirement:
    """A preparation in use, as its source states it."""

    kind: str
    window_start: time | None
    window_end: time | None
    substance: Substance | None
    text: str
    quote: str
    origin: str
    origin_tool: str
    source: Source
    review: Review


def _substance(row: SubstanceRow | None) -> Substance | None:
    return None if row is None else Substance(row.pk, row.name)


def _analyte(row: Biomarker) -> Analyte:
    return Analyte(row.loinc_code, row.name)


def _source(row: PlanningRow) -> Source:
    stored = row.source
    return Source(
        name=stored.name,
        version=stored.version,
        licence=stored.licence,
        url=stored.url,
        retrieved_on=stored.retrieved_at,
    )


def _review(row: PlanningRow) -> Review:
    return Review(
        tool=row.review_tool,
        # The database refuses a planning row without it (`review_is_whole`).
        reviewed_on=cast(date, row.reviewed_on),
        verdict=row.review_verdict,
        text=row.review_text,
        resolved_by=row.resolved_by or None,
        resolved_on=row.resolved_on,
    )


def _rule(row: SafetyRule) -> Rule:
    return Rule(
        id=row.pk,
        substance=_substance(row.substance),
        analyte=_analyte(row.biomarker),
        area=row.area,
        reason=row.reason,
        quote=row.quote,
        origin=row.origin,
        source=_source(row),
        review=_review(row),
        active_since=row.active_since,
        # The database refuses a rule in use without it (`active_has_first_day`).
        first_active_on=cast(date, row.first_active_on),
        origin_tool=row.origin_tool,
        interval_days_start=row.interval_days_start,
        interval_days=row.interval_days,
        applies_to=AppliesTo(row.age_min_years, row.age_max_years, row.sex),
    )


def _rules() -> tuple[Rule, ...]:
    rows = SafetyRule.objects.in_use().select_related(
        "source", "biomarker", "substance"
    )
    return tuple(_rule(row) for row in rows.order_by("pk"))


def _histories(protocols: Iterable[Protocol]) -> tuple[ProtocolHistory, ...]:
    return tuple(
        ProtocolHistory(
            id=protocol.pk,
            versions=tuple(protocol.versions.all()),
            in_effect_since=protocol.in_effect_since,
            tracked_since=protocol.tracked_since,
        )
        for protocol in protocols
    )


def _in_effect(histories: Iterable[ProtocolHistory], day: date) -> list[Snapshot]:
    found = (version_on(h.versions, h.in_effect_since, day) for h in histories)
    return [version.snapshot for version in found if version is not None]


def _named(snapshots: Iterable[Snapshot], facet: str, key: str) -> set[Any]:
    return {item[key] for s in snapshots for item in s[facet] if key in item}


def _substances(ids: set[int]) -> dict[int, Substance]:
    rows = SubstanceRow.objects.filter(pk__in=ids)
    return {row.pk: Substance(row.pk, row.name) for row in rows}


def _ingredients(owner: User, products: set[int]) -> dict[int, tuple[Substance, ...]]:
    """By product, only for the products of the owner."""
    found: defaultdict[int, tuple[Substance, ...]] = defaultdict(tuple)
    rows = ProductIngredient.objects.filter(
        product__owner=owner, product__in=products
    ).select_related("substance")
    for row in rows:
        found[row.product_id] += (Substance(row.substance.pk, row.substance.name),)
    return dict(found)


def _person(owner: User, day: date) -> Person:
    subject = subject_at(owner, day)
    sex = None if subject.sex == Sex.PREFER_NOT else subject.sex  # Q3529
    return Person(age_years=subject.age_years, sex=sex)


def _utc_day(moment: datetime | None) -> date | None:
    return None if moment is None else moment.astimezone(UTC).date()


def _results(owner: User) -> tuple[Result, ...]:
    rows = LabResult.objects.filter(report__owner=owner).order_by("pk")
    found = rows.values_list(
        "biomarker__loinc_code",
        "report_id",
        "validation_state",
        "collected_at",
        "getbased_provenance__entry_date",
        "reported_at",
        "getbased_provenance__flag",
    )
    return tuple(
        Result(code, report, state, _utc_day(taken), entered, _utc_day(reported), flag)
        for code, report, state, taken, entered, reported, flag in found
    )


def chosen_window_days(owner: User) -> int | None:
    """Within how many days the owner groups tests; None when nothing was chosen."""
    chosen = PlannerSetting.objects.filter(owner=owner).first()
    return None if chosen is None else chosen.window_days


def _contested(
    row: dict[str, Any],
    substances: Mapping[int, Substance],
    analytes: Mapping[int, Analyte],
) -> ContestedRule:
    about = row["substance"]
    return ContestedRule(
        substance=None if about is None else substances[about],
        analyte=analytes[row["biomarker"]],
        area=row["area"],
        review_text=row["review_text"],
        applies_to=AppliesTo(row["age_min_years"], row["age_max_years"], row["sex"]),
    )


def _plan_inputs(
    owner: User, day: date, histories: tuple[ProtocolHistory, ...]
) -> PlanInputs:
    snapshots = _in_effect(histories, day)
    waiting = list(SafetyRule.objects.awaiting_resolution())
    substances = _substances(
        _named(snapshots, "interventions", "substance_id")
        | {row["substance"] for row in waiting if row["substance"] is not None}
    )
    declared = _named(snapshots, "measures", "loinc_code")
    markers = Biomarker.objects.filter(
        Q(loinc_code__in=declared) | Q(pk__in={row["biomarker"] for row in waiting})
    )
    analytes = {row.pk: _analyte(row) for row in markers}
    products = _named(snapshots, "interventions", "product_id")
    known = Catalog(substances, _ingredients(owner, products))
    in_effect = (
        protocol_in_effect(h.id, h.versions, h.in_effect_since, day, known)
        for h in histories
    )
    return PlanInputs(
        protocols=tuple(p for p in in_effect if p is not None),
        analytes=tuple(analytes.values()),
        rules=_rules(),
        contested=tuple(_contested(row, substances, analytes) for row in waiting),
        person=_person(owner, day),
    )


def stored_inputs(owner: User, day: date) -> StoredInputs:
    """Everything the plan of `owner` for `day` rests on, except the preparations."""
    protocols = Protocol.objects.filter(owner=owner).prefetch_related("versions")
    histories = _histories(protocols)
    window_days = chosen_window_days(owner) or 0  # nothing chosen counts as 0 (Q3647)
    return StoredInputs(
        plan=_plan_inputs(owner, day, histories),
        due=DueInputs(day, histories, _results(owner), window_days),
        titles={protocol.pk: protocol.title for protocol in protocols},
    )


def _preparation_order(row: PreparationRequirement) -> tuple[int, int]:
    return (PreparationKind.values.index(row.kind), row.substance_id or 0)


def _requirement(row: PreparationRequirement) -> Requirement:
    return Requirement(
        kind=row.kind,
        window_start=row.window_start,
        window_end=row.window_end,
        substance=_substance(row.substance),
        text=row.text,
        quote=row.quote,
        origin=row.origin,
        origin_tool=row.origin_tool,
        source=_source(row),
        review=_review(row),
    )


def requirements(loinc_codes: Iterable[str]) -> dict[str, tuple[Requirement, ...]]:
    """The preparations in use of each analyte, in the order of `PreparationKind`."""
    rows = (
        PreparationRequirement.objects.in_use()
        .filter(biomarker__loinc_code__in=set(loinc_codes))
        .select_related("source", "biomarker", "substance")
    )
    found: defaultdict[str, tuple[Requirement, ...]] = defaultdict(tuple)
    for row in sorted(rows, key=_preparation_order):
        found[row.biomarker.loinc_code] += (_requirement(row),)
    return dict(found)

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What the panel and its dates are computed from (M05 design 2, 3.4 and 3.5, MVP 1 design
3 and 6): plain, frozen data. Nothing here reads the database; whoever has the stored rows
fills these in (b3 part 2).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

from protocols.models import ProtocolVersion
from protocols.timeline import Versions, version_on

CONTESTED = "contested"


@dataclass(frozen=True, order=True)
class Analyte:
    """An analyte of the registry; `loinc_code` identifies it."""

    loinc_code: str
    name: str


@dataclass(frozen=True, order=True)
class Substance:
    id: int
    name: str


@dataclass(frozen=True)
class Intervention:
    """`position` is the index in the version. `chosen` is the substance the owner linked,
    `ingredients` are those of the product it names."""

    position: int
    name: str
    chosen: Substance | None = None
    ingredients: tuple[Substance, ...] = ()
    phase: str | None = None


@dataclass(frozen=True)
class Measure:
    position: int
    loinc_code: str
    purpose: str
    interval_days: int | None = None
    optional: bool = False


@dataclass(frozen=True)
class ProtocolInEffect:
    """One protocol as its version in effect on the stated day describes it."""

    id: int
    version: int
    state: str
    interventions: tuple[Intervention, ...] = ()
    measures: tuple[Measure, ...] = ()


@dataclass(frozen=True)
class AppliesTo:
    """Who a rule is for; None = everybody. Age in whole years, minimum included and
    maximum excluded, as in `terminology.StratifiedRange`."""

    age_min_years: int | None = None
    age_max_years: int | None = None
    sex: str | None = None


@dataclass(frozen=True)
class Person:
    """None = not known; "prefer not to say" is None too (Q3529)."""

    age_years: int | None = None
    sex: str | None = None


@dataclass(frozen=True)
class Source:
    name: str
    version: str
    licence: str
    url: str
    retrieved_on: date


@dataclass(frozen=True)
class Review:
    tool: str
    reviewed_on: date
    verdict: str
    text: str
    resolved_by: str | None = None
    resolved_on: date | None = None


@dataclass(frozen=True)
class Rule:
    """A rule in use. Without a substance it is a Safety Core item. `active_since` is
    None on a stored row that is not in use, such as a contested one that a person
    dropped: such a row is refused here (MVP 1 design 6). `first_active_on` is the day
    its identity first came into use: a new version of a rule does not restart a due date
    (MVP 1 design 3). `area` is a code of `RuleArea`."""

    id: int
    substance: Substance | None
    analyte: Analyte
    area: str
    reason: str
    quote: str
    origin: str
    source: Source
    review: Review
    active_since: date | None
    first_active_on: date
    origin_tool: str = ""
    interval_days_start: int | None = None
    interval_days: int | None = None
    applies_to: AppliesTo = AppliesTo()

    def __post_init__(self) -> None:
        if self.active_since is None:
            raise ValueError("a rule without active_since is not in use")
        if self.review.verdict == CONTESTED and self.review.resolved_by is None:
            raise ValueError(
                "a contested rule is not in use until a person resolves it"
            )


@dataclass(frozen=True)
class ContestedRule:
    """A rule that waits for a person: its identity and the text of its review. It has no
    field for an interval or a quotation, so the plan cannot show one."""

    substance: Substance | None
    analyte: Analyte
    area: str
    review_text: str
    applies_to: AppliesTo = AppliesTo()


@dataclass(frozen=True)
class PlanInputs:
    protocols: tuple[ProtocolInEffect, ...]
    analytes: tuple[Analyte, ...]
    rules: tuple[Rule, ...] = ()
    contested: tuple[ContestedRule, ...] = ()
    person: Person = Person()


@dataclass(frozen=True)
class ProtocolHistory:
    """All the versions of one protocol, ordered by number, with its two dates."""

    id: int
    versions: Versions
    in_effect_since: date | None
    tracked_since: date


@dataclass(frozen=True)
class Result:
    """One lab result of the owner, without its value. `getbased_flag` is None for a
    result that has no get-based provenance row."""

    loinc_code: str
    report_id: int
    validation_state: str
    collected_on: date | None = None
    entry_date: date | None = None
    reported_on: date | None = None
    getbased_flag: str | None = None

    @property
    def day(self) -> date | None:
        """Collection, else the entry date of a get-based import, else the report."""
        return self.collected_on or self.entry_date or self.reported_on


@dataclass(frozen=True)
class DueInputs:
    """What the dates are computed from, for the stated day `day`. `histories` holds every
    protocol of the owner, completed ones included (Q3598)."""

    day: date
    histories: tuple[ProtocolHistory, ...]
    results: tuple[Result, ...] = ()
    window_days: int = 0


@dataclass(frozen=True)
class Catalog:
    """The substances by id, and the ingredient substances of each product by its id."""

    substances: Mapping[int, Substance]
    ingredients: Mapping[int, tuple[Substance, ...]]


def _intervention(position: int, item: dict[str, Any], known: Catalog) -> Intervention:
    return Intervention(
        position=position,
        name=item["name"],
        chosen=known.substances.get(item.get("substance_id", 0)),
        ingredients=known.ingredients.get(item.get("product_id", 0), ()),
        phase=item.get("phase"),
    )


def _measure(position: int, item: dict[str, Any]) -> Measure:
    return Measure(
        position=position,
        loinc_code=item["loinc_code"],
        purpose=item["purpose"],
        interval_days=item.get("interval_days"),
        optional=item.get("optional", False),
    )


def _from_version(
    protocol_id: int, version: ProtocolVersion, known: Catalog
) -> ProtocolInEffect:
    snapshot = version.snapshot
    return ProtocolInEffect(
        id=protocol_id,
        version=version.number,
        state=snapshot["state"],
        interventions=tuple(
            _intervention(i, item, known)
            for i, item in enumerate(snapshot["interventions"])
        ),
        measures=tuple(
            _measure(i, item) for i, item in enumerate(snapshot["measures"])
        ),
    )


def protocol_in_effect(
    protocol_id: int,
    versions: Versions,
    since: date | None,
    day: date,
    known: Catalog,
) -> ProtocolInEffect | None:
    """The protocol as it was in effect on `day`; None when no version was (a Draft).

    A substance or product that `known` does not hold gives no link; an intervention left
    without any link is listed as not checked."""
    version = version_on(versions, since, day)
    return None if version is None else _from_version(protocol_id, version, known)

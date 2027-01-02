# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Which tests belong in a person's plan, why, how often, and what could not be checked
(M05 design 3.4 and 4, MVP 1 design 6). Pure functions: no query, no AI, no sentence.

Due dates and statuses are not here (M05 b4). Each reason keeps its own interval, because
the dates of design 3.5 are computed for each reason.
"""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from protocols.models import State

from .inputs import (
    Analyte,
    AppliesTo,
    ContestedRule,
    Person,
    PlanInputs,
    ProtocolInEffect,
    Rule,
    Substance,
)
from .models import RuleArea

COUNTED_STATES = (State.ACTIVE, State.PAUSED)
START_PHASES = ("initiation", "titration")

SAFETY_CORE = "safety_core"
SAFETY_RULE = "safety_rule"
DECLARED_SAFETY = "declared_safety"
DECLARED_EFFICACY = "declared_efficacy"
BASELINE = "baseline"
REASONS = (SAFETY_CORE, SAFETY_RULE, DECLARED_SAFETY, DECLARED_EFFICACY, BASELINE)
SAFETY_REASONS = (SAFETY_CORE, SAFETY_RULE, DECLARED_SAFETY)
REASON_OF_PURPOSE = {
    "safety": DECLARED_SAFETY,
    "efficacy": DECLARED_EFFICACY,
    "baseline": BASELINE,
}

NO_SAFETY_RULES = "no_safety_rules"
NO_SAFETY_CORE = "no_safety_core"
MISSING_PROFILE_FIELD = "missing_profile_field"  # Q3522
NO_RULE_FOR_SUBSTANCE = "no_rule_for_substance"
NO_RULE_FOR_PERSON = "no_rule_for_person"  # Q3523
NOT_LINKED = "not_linked"
RULE_CONTESTED = "rule_contested"
NO_PHASE = "no_phase"
NO_INTERVAL = "no_interval"
UNKNOWN_CODE = "unknown_code"
GAPS = (
    NO_SAFETY_RULES,
    NO_SAFETY_CORE,
    MISSING_PROFILE_FIELD,
    NO_RULE_FOR_SUBSTANCE,
    NO_RULE_FOR_PERSON,
    NOT_LINKED,
    RULE_CONTESTED,
    NO_PHASE,
    NO_INTERVAL,
    UNKNOWN_CODE,
)
DATE_OF_BIRTH = "date_of_birth"
SEX = "sex"


@dataclass(frozen=True, order=True)
class InterventionRef:
    protocol_id: int
    position: int
    name: str


@dataclass(frozen=True)
class Reason:
    """Why an analyte is in the panel. `interval_days` is what this reason alone states
    for the phase, if anything. Of the rules of one substance and one area,
    `gives_interval` marks the one whose interval is used."""

    code: str
    protocol_id: int | None = None  # None for the Safety Core
    measure_position: int | None = None
    intervention: InterventionRef | None = None
    phase: str | None = None
    substance: Substance | None = None
    as_ingredient: bool = False
    rule: Rule | None = None
    optional: bool = False
    interval_days: int | None = None
    gives_interval: bool = False

    @property
    def safety(self) -> bool:
        return self.code in SAFETY_REASONS and not self.optional

    @property
    def subject(self) -> tuple[object, ...]:
        """What the reason is about, whatever the area of its rule."""
        return (
            self.code,
            self.protocol_id,
            self.measure_position,
            self.intervention,
            self.substance,
        )


@dataclass(frozen=True)
class PanelItem:
    analyte: Analyte
    reasons: tuple[Reason, ...]


@dataclass(frozen=True)
class Gap:
    """What could not be checked: a code with its parameters. In a gap about rules,
    `substance` None means the Safety Core."""

    code: str
    interventions: tuple[InterventionRef, ...] = ()
    substance: Substance | None = None
    as_ingredient: bool = False
    analyte: Analyte | None = None
    reason: str = ""
    loinc_code: str = ""
    profile_field: str = ""
    review_text: str = ""
    applies_to: AppliesTo | None = None
    area: str = ""


@dataclass(frozen=True)
class Panel:
    items: tuple[PanelItem, ...]
    gaps: tuple[Gap, ...]


@dataclass(frozen=True)
class _Link:
    """One substance of one intervention."""

    intervention: InterventionRef
    phase: str | None
    substance: Substance
    as_ingredient: bool


def _missing_fields(who: AppliesTo, person: Person) -> tuple[str, ...] | None:
    """What the profile lacks to say whether a rule applies: nothing when it applies,
    None when what is known already excludes the person."""
    missing = []
    low, high = who.age_min_years, who.age_max_years
    if low is not None or high is not None:
        age = person.age_years
        if age is None:
            missing.append(DATE_OF_BIRTH)
        elif (low is not None and age < low) or (high is not None and age >= high):
            return None
    if who.sex is not None:
        if person.sex is None:
            missing.append(SEX)
        elif person.sex != who.sex:
            return None
    return tuple(missing)


def _applying(rules: Iterable[Rule], person: Person) -> list[Rule]:
    return [r for r in rules if _missing_fields(r.applies_to, person) == ()]


def specificity(who: AppliesTo) -> int:
    has_age_band = who.age_min_years is not None or who.age_max_years is not None
    return int(has_age_band) + int(who.sex is not None)


def _usable_interval(rule: Rule, phase: str | None) -> int | None:
    """The interval the rule states for the phase, never that of the other one."""
    if rule.substance is None:
        return rule.interval_days
    if phase is None:
        stored = (rule.interval_days_start, rule.interval_days)
        return min((days for days in stored if days is not None), default=None)
    return rule.interval_days_start if phase in START_PHASES else rule.interval_days


def _interval_giver(rules: Iterable[Rule], phase: str | None) -> int | None:
    """The id of the most specific rule with a usable interval. The loader refuses two
    equally specific ones; should they be met, the shorter interval is used (Q3528)."""
    ranked = [
        (-specificity(rule.applies_to), days, rule.id)
        for rule in rules
        if (days := _usable_interval(rule, phase)) is not None
    ]
    return min(ranked)[2] if ranked else None


def _rule_reasons(
    rules: Iterable[Rule], person: Person, link: _Link | None
) -> Iterator[tuple[Analyte, Reason]]:
    """One reason for each applying rule of a linked substance; without a link, of the
    Safety Core. Each area chooses its interval among its own rules only."""
    phase = link.phase if link else None
    by_area: defaultdict[tuple[Analyte, str], list[Rule]] = defaultdict(list)
    for rule in _applying(rules, person):
        by_area[(rule.analyte, rule.area)].append(rule)
    for (analyte, _), group in by_area.items():
        giver = _interval_giver(group, phase)
        for rule in group:
            yield (
                analyte,
                Reason(
                    code=SAFETY_RULE if link else SAFETY_CORE,
                    protocol_id=link.intervention.protocol_id if link else None,
                    intervention=link.intervention if link else None,
                    phase=phase,
                    substance=rule.substance,
                    as_ingredient=link.as_ingredient if link else False,
                    rule=rule,
                    interval_days=_usable_interval(rule, phase),
                    gives_interval=rule.id == giver,
                ),
            )


def _declared_reasons(
    protocols: Iterable[ProtocolInEffect], known: dict[str, Analyte]
) -> Iterator[tuple[Analyte, Reason]]:
    for protocol in protocols:
        for measure in protocol.measures:
            if measure.loinc_code not in known:
                continue
            code = REASON_OF_PURPOSE[measure.purpose]
            # A baseline is asked once, whatever interval was typed (design 3.4).
            days = None if code == BASELINE else measure.interval_days
            yield (
                known[measure.loinc_code],
                Reason(
                    code=code,
                    protocol_id=protocol.id,
                    measure_position=measure.position,
                    optional=measure.optional,
                    interval_days=days,
                    gives_interval=days is not None,
                ),
            )


def _links(protocols: Iterable[ProtocolInEffect]) -> Iterator[_Link]:
    """Each substance of each intervention once; the chosen one is not an ingredient."""
    for protocol in protocols:
        for item in protocol.interventions:
            ref = InterventionRef(protocol.id, item.position, item.name)
            if item.chosen is not None:
                yield _Link(ref, item.phase, item.chosen, False)
            for substance in set(item.ingredients) - {item.chosen}:
                yield _Link(ref, item.phase, substance, True)


def _area_order(area: str) -> int:
    return RuleArea.values.index(area)


def _reason_key(reason: Reason) -> tuple[int, ...]:
    return (
        REASONS.index(reason.code),
        reason.protocol_id or 0,
        reason.measure_position or 0,
        reason.intervention.position if reason.intervention else 0,
        reason.substance.id if reason.substance else 0,
        _area_order(reason.rule.area) if reason.rule else 0,
        reason.rule.id if reason.rule else 0,
    )


def _items(rows: Iterable[tuple[Analyte, Reason]]) -> tuple[PanelItem, ...]:
    by_analyte: defaultdict[Analyte, list[Reason]] = defaultdict(list)
    for analyte, reason in rows:
        by_analyte[analyte].append(reason)
    return tuple(
        PanelItem(analyte, tuple(sorted(by_analyte[analyte], key=_reason_key)))
        for analyte in sorted(by_analyte)
    )


def _table_gaps(rules: Iterable[Rule]) -> Iterator[Gap]:
    """No rule in use at all, or no Safety Core item among them."""
    subjects = {rule.substance for rule in rules}
    if not subjects:
        yield Gap(NO_SAFETY_RULES)
    elif None not in subjects:
        yield Gap(NO_SAFETY_CORE)


def _profile_gaps(rules: Iterable[Rule], person: Person) -> Iterator[Gap]:
    fields = {f for r in rules for f in _missing_fields(r.applies_to, person) or ()}
    for field in fields:
        yield Gap(MISSING_PROFILE_FIELD, profile_field=field)


def _contested_gaps(
    links: list[_Link], contested: Iterable[ContestedRule], person: Person
) -> list[Gap]:
    """The contested rules of one subject, without those that are not for this person."""
    return [
        Gap(
            RULE_CONTESTED,
            interventions=_refs(links),
            substance=rule.substance,
            as_ingredient=_only_ingredient(links),
            analyte=rule.analyte,
            review_text=rule.review_text,
            applies_to=rule.applies_to,
            area=rule.area,
        )
        for rule in contested
        if _missing_fields(rule.applies_to, person) is not None
    ]


def _refs(links: Iterable[_Link]) -> tuple[InterventionRef, ...]:
    return tuple(sorted(link.intervention for link in links))


def _only_ingredient(links: list[_Link]) -> bool:
    return bool(links) and all(link.as_ingredient for link in links)


def _unchecked(code: str, links: list[_Link]) -> Gap:
    return Gap(
        code,
        interventions=_refs(links),
        substance=links[0].substance if links else None,
        as_ingredient=_only_ingredient(links),
    )


def _uncovered_gaps(
    links: list[_Link],
    rules: list[Rule],
    contested: list[ContestedRule],
    person: Person,
) -> list[Gap]:
    """Whether one linked substance (without links, the Safety Core) has no rule at all,
    or none for this person."""
    if _applying(rules, person):
        return []
    if rules or (links and contested):
        return [_unchecked(NO_RULE_FOR_PERSON, links)]
    return [_unchecked(NO_RULE_FOR_SUBSTANCE, links)] if links else []


def _link_gaps(
    protocols: Iterable[ProtocolInEffect], links: Iterable[_Link]
) -> Iterator[Gap]:
    linked = {link.intervention for link in links}
    for protocol in protocols:
        for item in protocol.interventions:
            ref = InterventionRef(protocol.id, item.position, item.name)
            if ref not in linked:
                yield Gap(NOT_LINKED, interventions=(ref,))


def _code_gaps(
    protocols: Iterable[ProtocolInEffect], known: dict[str, Analyte]
) -> Iterator[Gap]:
    declared = {m.loinc_code for p in protocols for m in p.measures}
    for code in declared - known.keys():
        yield Gap(UNKNOWN_CODE, loinc_code=code)


def _phase_gaps(items: Iterable[PanelItem]) -> Iterator[Gap]:
    """Each intervention with an applying rule and no declared phase."""
    reasons = [reason for item in items for reason in item.reasons]
    for ref in {r.intervention for r in reasons if r.phase is None}:
        if ref is not None:
            yield Gap(NO_PHASE, interventions=(ref,))


def _interval_gaps(item: PanelItem) -> Iterator[Gap]:
    """One gap for each kind of reason and substance without an interval (Q3527). The
    interval of one area is enough: the test then has a date (Q4174)."""
    timed = {reason.subject for reason in item.reasons if reason.gives_interval}
    untimed: defaultdict[tuple[str, Substance | None], set[InterventionRef]]
    untimed = defaultdict(set)
    for reason in item.reasons:
        if reason.code != BASELINE and reason.subject not in timed:
            refs = untimed[(reason.code, reason.substance)]
            if reason.intervention is not None:
                refs.add(reason.intervention)
    for (code, substance), refs in untimed.items():
        yield Gap(
            NO_INTERVAL,
            interventions=tuple(sorted(refs)),
            substance=substance,
            analyte=item.analyte,
            reason=code,
        )


def _gap_key(gap: Gap) -> tuple[object, ...]:
    who = gap.applies_to or AppliesTo()
    return (
        GAPS.index(gap.code),
        gap.profile_field,
        gap.interventions,
        gap.substance.id if gap.substance else 0,
        gap.analyte.loinc_code if gap.analyte else gap.loinc_code,
        gap.reason,
        _area_order(gap.area) if gap.area else -1,
        -1 if who.age_min_years is None else who.age_min_years,
        -1 if who.age_max_years is None else who.age_max_years,
        who.sex or "",
        gap.review_text,
    )


def _by_subject[R: (Rule, ContestedRule)](
    rows: Iterable[R],
) -> defaultdict[Substance | None, list[R]]:
    grouped: defaultdict[Substance | None, list[R]] = defaultdict(list)
    for row in rows:
        grouped[row.substance].append(row)
    return grouped


def _apply_rules(
    inputs: PlanInputs, subjects: dict[Substance | None, list[_Link]]
) -> tuple[list[tuple[Analyte, Reason]], list[Gap]]:
    """The reasons that the rules give, and what they leave unchecked."""
    person = inputs.person
    rules, contested = _by_subject(inputs.rules), _by_subject(inputs.contested)
    rows: list[tuple[Analyte, Reason]] = []
    gaps: list[Gap] = []
    for subject, links in subjects.items():
        own, waiting = rules[subject], contested[subject]
        for link in links or (None,):
            rows += _rule_reasons(own, person, link)
        under_review = _contested_gaps(links, waiting, person)
        gaps += under_review
        # Without any rule, `no_safety_rules` stands for every substance (design 4).
        if inputs.rules and not under_review:
            gaps += _uncovered_gaps(links, own, waiting, person)
    gaps += _profile_gaps((rule for s in subjects for rule in rules[s]), person)
    return rows, gaps


def compute_panel(inputs: PlanInputs) -> Panel:
    """The panel and its gaps, in a fixed order whatever the order of the inputs."""
    known = {analyte.loinc_code: analyte for analyte in inputs.analytes}
    protocols = [p for p in inputs.protocols if p.state in COUNTED_STATES]
    links = list(_links(protocols))
    # The subject None is the Safety Core: only for who has a protocol that counts.
    subjects: dict[Substance | None, list[_Link]] = {None: []} if protocols else {}
    for link in links:
        subjects.setdefault(link.substance, []).append(link)

    rows, gaps = _apply_rules(inputs, subjects)
    items = _items([*rows, *_declared_reasons(protocols, known)])
    gaps += _table_gaps(inputs.rules)
    gaps += _link_gaps(protocols, links)
    gaps += _phase_gaps(items)
    gaps += (gap for item in items for gap in _interval_gaps(item))
    gaps += _code_gaps(protocols, known)
    return Panel(items=items, gaps=tuple(sorted(gaps, key=_gap_key)))

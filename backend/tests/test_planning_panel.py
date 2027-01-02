# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The panel and what could not be checked (M05 b3 part 1, design 3.4 and 4; MVP 1 design
6). No database: a query fails the test. Every name, code, interval and source is
invented."""

import random
from dataclasses import astuple, replace
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from planning import panel as engine
from planning.inputs import (
    Analyte,
    AppliesTo,
    Catalog,
    ContestedRule,
    Intervention,
    Measure,
    Person,
    PlanInputs,
    ProtocolInEffect,
    Review,
    Rule,
    Source,
    Substance,
    protocol_in_effect,
)
from planning.panel import Gap, InterventionRef, Panel, Reason, compute_panel
from protocols.models import ProtocolVersion

DAY = date(2026, 3, 2)
SUB_A, SUB_B, SUB_C = (Substance(i, f"Substance {x}") for i, x in enumerate("ABC", 1))
MARK_A, MARK_B, MARK_C = (Analyte(f"0000-{x}", f"Marker {x}") for x in "ABC")
SOURCE = Source("Invented source", "0", "none", "https://example.invalid/", DAY)
REVIEW = Review("invented-tool", DAY, "confirmed", "Invented review.")
ADULT_BAND = AppliesTo(age_min_years=30, age_max_years=40)


def _rule(id_: int, substance: Substance | None, analyte: Analyte, **over: Any) -> Rule:
    texts = {"reason": f"Reason {id_}", "quote": f"Quotation {id_}"}
    given = {"area": "us", "source": SOURCE, "review": REVIEW, "active_since": DAY}
    fields = {**texts, "origin": "person", "first_active_on": DAY, **given, **over}
    return Rule(id=id_, substance=substance, analyte=analyte, **fields)


def _take(position: int, substance: Substance | None, **over: Any) -> Intervention:
    name = substance.name if substance else "Something"
    return Intervention(position, name, chosen=substance, **over)


def _protocol(
    *items: Intervention, id_: int = 1, state: str = "active", **over: Any
) -> ProtocolInEffect:
    return ProtocolInEffect(id_, 1, state, interventions=items, **over)


def _panel(
    *protocols: ProtocolInEffect, rules: tuple[Rule, ...] = (), **over: Any
) -> Panel:
    analytes = (MARK_A, MARK_B, MARK_C)
    return compute_panel(PlanInputs(protocols, analytes, rules=rules, **over))


def _codes(panel: Panel) -> list[str]:
    return [item.analyte.loinc_code for item in panel.items]


def _reasons(panel: Panel, analyte: Analyte) -> tuple[Reason, ...]:
    return next(item.reasons for item in panel.items if item.analyte == analyte)


def _gaps(panel: Panel, code: str) -> list[Gap]:
    return [gap for gap in panel.gaps if gap.code == code]


def _used(panel: Panel, analyte: Analyte) -> list[tuple[int, int | None]]:
    """(rule, interval) of the reasons whose interval is used."""
    return [
        (r.rule.id, r.interval_days)
        for r in _reasons(panel, analyte)
        if r.rule and r.gives_interval
    ]


def _version(number: int, offset: int, state: str, *names: str) -> ProtocolVersion:
    ids = {"Substance A": 1, "Substance B": 2}
    items = [{"name": n, "substance_id": ids[n], "phase": "titration"} for n in names]
    return ProtocolVersion(
        number=number,
        created_at=datetime(2026, 3, 2, 12, tzinfo=UTC) + timedelta(days=offset),
        snapshot={"state": state, "interventions": items, "measures": []},
    )


CATALOG = Catalog({1: SUB_A, 2: SUB_B}, {7: (SUB_A, SUB_B)})


def _on(versions: list[ProtocolVersion], offset: int, *rules: Rule) -> Panel:
    day = DAY + timedelta(days=offset)
    protocol = protocol_in_effect(1, versions, None, day, CATALOG)
    return _panel(*([protocol] if protocol else []), rules=rules)


# scenario: measurement-planning::adding-a-nephrotoxic-compound-expands-the-panel
def test_adding_a_substance_with_a_rule_adds_its_marker_with_the_reason():
    versions = [
        _version(1, 0, "active", "Substance B"),
        _version(2, 5, "active", "Substance B", "Substance A"),
    ]
    rule = _rule(1, SUB_A, MARK_A, interval_days_start=11)
    assert _codes(_on(versions, 4, rule)) == []
    after = _on(versions, 5, rule)
    assert _codes(after) == ["0000-A"]
    (reason,) = _reasons(after, MARK_A)
    assert (reason.code, reason.substance, reason.safety) == (
        "safety_rule",
        SUB_A,
        True,
    )
    assert reason.rule is not None and reason.rule.reason == "Reason 1"
    assert reason.intervention == InterventionRef(1, 1, "Substance A")
    assert reason.interval_days == 11


# scenario: measurement-planning::removing-the-compound-removes-its-markers
@pytest.mark.parametrize("last", [("active", "Substance B"), ("completed",)])
def test_a_removed_substance_or_a_completed_protocol_leaves_no_marker(last):
    state, *names = last
    versions = [
        _version(1, 0, "active", "Substance A", "Substance B"),
        _version(2, 5, state, *names),
    ]
    rules = (_rule(1, SUB_A, MARK_A), _rule(2, SUB_B, MARK_B))
    assert _codes(_on(versions, 4, *rules)) == ["0000-A", "0000-B"]
    assert _codes(_on(versions, 5, *rules)) == (["0000-B"] if names else [])


def test_a_marker_shared_with_another_substance_stays():
    rules = (_rule(1, SUB_A, MARK_A), _rule(2, SUB_B, MARK_A))
    both = _panel(_protocol(_take(0, SUB_A), _take(1, SUB_B)), rules=rules)
    assert [r.substance for r in _reasons(both, MARK_A)] == [SUB_A, SUB_B]
    one = _panel(_protocol(_take(1, SUB_B)), rules=rules)
    assert [r.substance for r in _reasons(one, MARK_A)] == [SUB_B]


def test_a_draft_gives_nothing_and_a_paused_protocol_counts():
    rules = (_rule(1, SUB_A, MARK_A), _rule(2, None, MARK_B))
    assert _on([], 0, *rules).items == ()
    for state, codes in (("paused", ["0000-A", "0000-B"]), ("completed", [])):
        found = _panel(_protocol(_take(0, SUB_A), state=state), rules=rules)
        assert _codes(found) == codes


# scenario: measurement-planning::every-marker-states-why-it-is-in-the-panel
def test_one_line_carries_both_reasons_each_with_its_source():
    other = replace(SOURCE, name="Other invented source")
    rules = (
        _rule(1, SUB_A, MARK_A, source=other, origin="ai", origin_tool="tool"),
        _rule(2, None, MARK_A, interval_days=50),
    )
    found = _panel(_protocol(_take(0, SUB_A)), rules=rules)
    assert _codes(found) == ["0000-A"]
    core, rule = _reasons(found, MARK_A)
    assert (core.code, rule.code) == ("safety_core", "safety_rule")
    assert core.rule is not None and rule.rule is not None
    assert (core.rule.source, rule.rule.source) == (SOURCE, other)
    assert (core.rule.quote, rule.rule.quote) == ("Quotation 2", "Quotation 1")
    assert (rule.rule.origin, rule.rule.origin_tool) == ("ai", "tool")
    assert rule.rule.review == REVIEW
    assert (core.interval_days, core.protocol_id) == (50, None)


# scenario: measurement-planning::declared-measures-join-the-panel
def test_declared_measures_are_in_the_panel_with_their_purpose():
    measures = (
        Measure(0, "0000-A", "efficacy", interval_days=20),
        Measure(1, "0000-B", "safety", interval_days=30, optional=True),
        Measure(2, "0000-C", "baseline", interval_days=40),
        Measure(3, "0000-C", "safety", interval_days=60),
    )
    found = _panel(_protocol(measures=measures))
    rows = [
        (i.analyte.loinc_code, r.code, r.optional, r.safety, r.interval_days)
        for i in found.items
        for r in i.reasons
    ]
    assert rows == [
        ("0000-A", "declared_efficacy", False, False, 20),
        ("0000-B", "declared_safety", True, False, 30),
        ("0000-C", "declared_safety", False, True, 60),
        ("0000-C", "baseline", False, False, None),
    ]
    assert _gaps(found, "no_interval") == []


# scenario: measurement-planning::a-product-links-its-ingredients
def test_both_ingredients_of_a_product_bring_their_rules():
    snapshot = {
        "state": "active",
        "interventions": [{"name": "Product P", "product_id": 7}],
        "measures": [],
    }
    version = _version(1, 0, "active")
    version.snapshot = snapshot
    rules = (_rule(1, SUB_A, MARK_A), _rule(2, SUB_B, MARK_B))
    found = _on([version], 0, *rules)
    assert _codes(found) == ["0000-A", "0000-B"]
    for analyte in (MARK_A, MARK_B):
        (reason,) = _reasons(found, analyte)
        assert reason.intervention == InterventionRef(1, 0, "Product P")
        assert reason.as_ingredient
    assert _gaps(found, "not_linked") == []


def test_a_substance_chosen_and_also_an_ingredient_counts_once():
    item = _take(0, SUB_A, ingredients=(SUB_A, SUB_B))
    found = _panel(_protocol(item), rules=(_rule(1, SUB_A, MARK_A),))
    (reason,) = _reasons(found, MARK_A)
    assert not reason.as_ingredient


# scenario: measurement-planning::an-unlinked-intervention-is-listed-as-not-checked
def test_an_unlinked_intervention_is_named():
    protocol = _protocol(_take(0, SUB_A), _take(1, None))
    found = _panel(protocol, rules=(_rule(1, SUB_A, MARK_A),))
    refs = (InterventionRef(1, 1, "Something"),)
    assert _gaps(found, "not_linked") == [Gap("not_linked", interventions=refs)]


def test_a_link_the_catalog_does_not_hold_is_not_a_link():
    version = _version(1, 0, "active")
    lost = [{"name": "Lost", "substance_id": 99, "product_id": 98}]
    version.snapshot = {"state": "active", "interventions": lost, "measures": []}
    (gap,) = _gaps(_on([version], 0), "not_linked")
    assert gap.interventions[0].name == "Lost"


# scenario: measurement-planning::a-linked-substance-without-a-rule-is-listed
def test_a_substance_without_a_rule_is_named_once_and_the_other_is_not():
    product = Intervention(1, "Product P", ingredients=(SUB_A, SUB_B))
    protocol = _protocol(_take(0, SUB_A), product, _take(2, SUB_C))
    second = _protocol(_take(0, SUB_C), id_=2)
    found = _panel(protocol, second, rules=(_rule(1, SUB_A, MARK_A),))
    gaps = _gaps(found, "no_rule_for_substance")
    assert [(g.substance, g.as_ingredient) for g in gaps] == [
        (SUB_B, True),
        (SUB_C, False),
    ]
    assert gaps[0].interventions == (InterventionRef(1, 1, "Product P"),)
    assert [ref.protocol_id for ref in gaps[1].interventions] == [1, 2]


def test_without_any_rule_one_entry_stands_for_all():
    found = _panel(_protocol(_take(0, SUB_A), _take(1, SUB_B)))
    assert [gap.code for gap in found.gaps] == ["no_safety_rules"]


def test_rules_without_a_safety_core_item_say_so():
    protocol = _protocol(_take(0, SUB_A))
    rule = _rule(1, SUB_A, MARK_A)
    found = _panel(protocol, rules=(rule,))
    assert len(_gaps(found, "no_safety_core")) == 1
    assert _gaps(found, "no_safety_rules") == []
    with_core = _panel(protocol, rules=(rule, _rule(2, None, MARK_B)))
    assert _gaps(with_core, "no_safety_core") == []


# scenario: measurement-planning::a-measure-with-an-unknown-code-is-listed
def test_an_unknown_code_is_listed_and_the_rest_is_computed():
    measures = (Measure(0, "0000-Z", "safety"), Measure(1, "0000-A", "safety"))
    found = _panel(_protocol(measures=measures))
    assert _gaps(found, "unknown_code") == [Gap("unknown_code", loinc_code="0000-Z")]
    assert _codes(found) == ["0000-A"]


# scenario: measurement-planning::a-contested-rule-is-not-used
def test_a_contested_rule_gives_a_gap_with_its_review_and_no_marker():
    waiting = ContestedRule(SUB_A, MARK_A, "cn", "Invented doubt.", ADULT_BAND)
    found = _panel(
        _protocol(_take(0, SUB_A), _take(1, SUB_B)),
        rules=(_rule(1, SUB_B, MARK_B),),
        contested=(waiting,),
        person=Person(age_years=35),
    )
    assert _codes(found) == ["0000-B"]
    assert _gaps(found, "rule_contested") == [
        Gap(
            "rule_contested",
            interventions=(InterventionRef(1, 0, "Substance A"),),
            substance=SUB_A,
            analyte=MARK_A,
            review_text="Invented doubt.",
            applies_to=ADULT_BAND,
            area="cn",
        )
    ]
    assert _gaps(found, "no_rule_for_substance") == []


def test_a_contested_row_planted_among_the_rules_in_use_is_refused():
    doubt = replace(REVIEW, verdict="contested")
    planted = {"interval_days": 777, "quote": "Every 777 days"}
    with pytest.raises(ValueError, match="contested"):
        _rule(1, SUB_A, MARK_A, review=doubt, **planted)
    # Neither field exists on what the plan is given, nor on the gap it answers with.
    for kind in (ContestedRule, Gap):
        names = set(kind.__dataclass_fields__)
        assert not names & {"quote", "interval_days", "interval_days_start"}
    resolved = replace(doubt, resolved_by="Person R", resolved_on=DAY)
    rule = _rule(1, SUB_A, MARK_A, review=resolved, **planted)
    item = _take(0, SUB_A, phase="maintenance")
    assert _used(_panel(_protocol(item), rules=(rule,)), MARK_A) == [(1, 777)]


def test_a_contested_row_that_a_person_dropped_is_refused():
    dropped = Review("tool", DAY, "contested", "Doubt.", "Person R", DAY)
    with pytest.raises(ValueError, match="active_since"):
        _rule(1, SUB_A, MARK_A, review=dropped, active_since=None, interval_days=777)
    kept = _rule(1, SUB_A, MARK_A, review=dropped, active_since=DAY)
    assert kept.review == dropped


@pytest.mark.parametrize(("age", "listed"), [(35, 1), (None, 1), (50, 0)])
def test_a_contested_rule_for_another_age_is_not_this_persons(age, listed):
    found = _panel(
        _protocol(_take(0, SUB_A)),
        rules=(_rule(1, None, MARK_B),),
        contested=(ContestedRule(SUB_A, MARK_A, "us", "Doubt.", ADULT_BAND),),
        person=Person(age_years=age),
    )
    assert len(_gaps(found, "rule_contested")) == listed
    assert len(_gaps(found, "no_rule_for_person")) == 1 - listed


def test_only_contested_rules_are_no_rule_in_use():
    waiting = tuple(ContestedRule(who, MARK_A, "us", "D") for who in (None, SUB_A))
    protocol = _protocol(_take(0, SUB_A), _take(1, SUB_B))
    found = _panel(protocol, contested=waiting)
    codes = [gap.code for gap in found.gaps]
    assert codes == ["no_safety_rules", "rule_contested", "rule_contested"]
    assert [gap.substance for gap in found.gaps[1:]] == [None, SUB_A]


@pytest.mark.parametrize(
    ("phase", "start", "maintenance", "expected"),
    [
        ("initiation", 10, 90, 10),
        ("titration", 10, 90, 10),
        ("maintenance", 10, 90, 90),
        (None, 10, 90, 10),
        (None, None, 90, 90),
        (None, 10, None, 10),
        # Planted: only the interval of the other declared phase is stored.
        ("maintenance", 10, None, None),
        ("initiation", None, 90, None),
        ("titration", None, 90, None),
    ],
)
def test_the_interval_is_that_of_the_phase(phase, start, maintenance, expected):
    rule = _rule(1, SUB_A, MARK_A, interval_days_start=start, interval_days=maintenance)
    found = _panel(_protocol(_take(0, SUB_A, phase=phase)), rules=(rule,))
    (reason,) = _reasons(found, MARK_A)
    assert reason.interval_days == expected
    assert reason.gives_interval is (expected is not None)
    refs = (InterventionRef(1, 0, "Substance A"),)
    no_phase = [Gap("no_phase", interventions=refs)] if phase is None else []
    assert _gaps(found, "no_phase") == no_phase
    missing = Gap("no_interval", refs, SUB_A, analyte=MARK_A, reason="safety_rule")
    assert _gaps(found, "no_interval") == ([missing] if expected is None else [])


def test_no_interval_is_said_for_each_kind_of_reason_but_a_baseline():
    measures = (Measure(0, "0000-A", "efficacy"), Measure(1, "0000-A", "baseline"))
    protocol = _protocol(measures=measures)
    found = _panel(protocol, rules=(_rule(1, None, MARK_A),))
    gaps = _gaps(found, "no_interval")
    assert [gap.reason for gap in gaps] == ["declared_efficacy", "safety_core"]


def _for_everybody_and_band(
    everybody: dict[str, int], band: dict[str, int], phase: str, age: int | None = 35
) -> Panel:
    rules = (
        _rule(1, SUB_A, MARK_A, **everybody),
        _rule(2, SUB_A, MARK_A, applies_to=ADULT_BAND, **band),
    )
    protocol = _protocol(_take(0, SUB_A, phase=phase))
    return _panel(protocol, rules=rules, person=Person(age_years=age))


def _quotes(panel: Panel) -> list[str]:
    return [r.rule.quote for r in _reasons(panel, MARK_A) if r.rule]


# scenario: measurement-planning::the-rule-for-the-person-s-age-gives-the-interval
def test_the_rule_for_the_age_wins_even_when_its_interval_is_longer():
    found = _for_everybody_and_band(
        {"interval_days": 20}, {"interval_days": 70}, "maintenance"
    )
    assert _used(found, MARK_A) == [(2, 70)]
    assert _quotes(found) == ["Quotation 1", "Quotation 2"]
    assert all(r.rule and r.rule.source == SOURCE for r in _reasons(found, MARK_A))


# scenario: measurement-planning::a-rule-without-an-interval-hides-no-interval
def test_a_more_specific_rule_without_an_interval_hides_nothing():
    found = _for_everybody_and_band({"interval_days": 20}, {}, "maintenance")
    assert _used(found, MARK_A) == [(1, 20)]
    assert _quotes(found) == ["Quotation 1", "Quotation 2"]
    assert _gaps(found, "no_interval") == []


# scenario: measurement-planning::an-interval-for-another-phase-hides-no-interval
def test_a_more_specific_interval_for_the_other_phase_hides_nothing():
    found = _for_everybody_and_band(
        {"interval_days": 20}, {"interval_days_start": 5}, "maintenance"
    )
    assert _used(found, MARK_A) == [(1, 20)]
    assert _quotes(found) == ["Quotation 1", "Quotation 2"]


# scenario: measurement-planning::age-not-known
def test_with_the_age_unknown_only_the_rule_for_everybody_applies():
    found = _for_everybody_and_band(
        {"interval_days": 20}, {"interval_days": 5}, "maintenance", age=None
    )
    assert _used(found, MARK_A) == [(1, 20)]
    assert _quotes(found) == ["Quotation 1"]
    assert _gaps(found, "missing_profile_field") == [
        Gap("missing_profile_field", profile_field="date_of_birth")
    ]


@pytest.mark.parametrize(
    ("age", "applies"), [(29, False), (30, True), (39, True), (40, False)]
)
def test_the_first_age_is_included_and_the_last_is_not(age, applies):
    rule = _rule(1, SUB_A, MARK_A, applies_to=ADULT_BAND)
    protocol = _protocol(_take(0, SUB_A))
    found = _panel(protocol, rules=(rule,), person=Person(age_years=age))
    assert bool(found.items) is applies
    assert len(_gaps(found, "no_rule_for_person")) == int(not applies)
    assert _gaps(found, "no_rule_for_substance") == []
    assert _gaps(found, "missing_profile_field") == []


@pytest.mark.parametrize(
    ("person", "fields"),
    [
        (Person(), ["date_of_birth", "sex"]),
        (Person(age_years=35), ["sex"]),
        (Person(sex="F"), ["date_of_birth"]),
        (Person(age_years=35, sex="F"), []),
        # What is known already excludes the person: nothing is missing.
        (Person(age_years=50), []),
        (Person(sex="M"), []),
    ],
)
def test_only_a_field_that_would_decide_is_missing(person, fields):
    who = replace(ADULT_BAND, sex="F")
    rules = (
        _rule(1, SUB_A, MARK_A, applies_to=who),
        _rule(2, SUB_B, MARK_B, applies_to=AppliesTo(sex="M")),  # not taken
    )
    found = _panel(_protocol(_take(0, SUB_A)), rules=rules, person=person)
    gaps = _gaps(found, "missing_profile_field")
    assert [gap.profile_field for gap in gaps] == fields


def test_a_safety_core_item_for_another_age_is_named_as_not_applied():
    rule = _rule(1, None, MARK_A, applies_to=ADULT_BAND)
    found = _panel(_protocol(), rules=(rule,), person=Person(age_years=50))
    assert [(g.code, g.substance) for g in found.gaps] == [("no_rule_for_person", None)]


def test_equally_specific_rules_give_the_shorter_interval():
    rules = (
        _rule(1, None, MARK_A, interval_days=40, applies_to=ADULT_BAND),
        _rule(2, None, MARK_A, interval_days=30, applies_to=AppliesTo(sex="F")),
    )
    person = Person(age_years=35, sex="F")
    assert _used(_panel(_protocol(), rules=rules, person=person), MARK_A) == [(2, 30)]


# --- the reference areas ------------------------------------------------------- #


def _by_area(panel: Panel) -> list[tuple[str, int | None, bool]]:
    return [
        (r.rule.area, r.interval_days, r.gives_interval)
        for r in _reasons(panel, MARK_A)
        if r.rule
    ]


# scenario: measurement-planning::rules-of-two-areas-stand-side-by-side
def test_each_area_gives_its_own_interval_in_a_fixed_order():
    rules = (
        _rule(1, SUB_A, MARK_A, area="none"),
        _rule(2, SUB_A, MARK_A, area="cn", interval_days=90),
        _rule(3, SUB_A, MARK_A, area="eu", interval_days=30),
        _rule(4, SUB_A, MARK_A, area="international", interval_days=90),
        _rule(5, SUB_A, MARK_A, area="us", interval_days=60),
    )
    protocol = _protocol(_take(0, SUB_A, phase="maintenance"))
    found = _panel(protocol, rules=rules)
    assert _by_area(found) == [
        ("us", 60, True),
        ("eu", 30, True),
        ("cn", 90, True),
        ("international", 90, True),
        ("none", None, False),
    ]


def test_an_area_never_lends_its_interval():
    rules = (
        _rule(1, SUB_A, MARK_A, interval_days=60),
        _rule(2, SUB_A, MARK_A, area="eu"),
    )
    protocol = _protocol(_take(0, SUB_A, phase="maintenance"))
    found = _panel(protocol, rules=rules)
    assert _by_area(found) == [("us", 60, True), ("eu", None, False)]
    # The test has a date, so nothing is missing (Q4174).
    assert _gaps(found, "no_interval") == []
    alone = _panel(protocol, rules=rules[1:])
    assert [gap.substance for gap in _gaps(alone, "no_interval")] == [SUB_A]


@pytest.mark.parametrize(
    ("phase", "given"),
    [
        ("titration", [("us", 10, True), ("eu", None, False)]),
        ("maintenance", [("us", 60, True), ("eu", 30, True)]),
        (None, [("us", 10, True), ("eu", 30, True)]),
    ],
)
def test_each_area_follows_the_declared_phase(phase, given):
    rules = (
        _rule(1, SUB_A, MARK_A, interval_days_start=10, interval_days=60),
        _rule(2, SUB_A, MARK_A, area="eu", interval_days=30),
    )
    found = _panel(_protocol(_take(0, SUB_A, phase=phase)), rules=rules)
    assert _by_area(found) == given


@pytest.mark.parametrize(
    ("age", "given"),
    [
        (35, [("us", 20, False), ("us", 70, True), ("eu", 50, True)]),
        (50, [("us", 20, True), ("eu", 50, True)]),
    ],
)
def test_an_age_band_in_one_area_decides_nothing_in_another(age, given):
    rules = (
        _rule(1, SUB_A, MARK_A, interval_days=20),
        _rule(2, SUB_A, MARK_A, interval_days=70, applies_to=ADULT_BAND),
        _rule(3, SUB_A, MARK_A, area="eu", interval_days=50),
    )
    protocol = _protocol(_take(0, SUB_A, phase="maintenance"))
    found = _panel(protocol, rules=rules, person=Person(age_years=age))
    assert _by_area(found) == given


# scenario: measurement-planning::an-area-without-a-rule-is-named
def test_an_area_left_out_for_an_unknown_age_comes_with_the_missing_field():
    """What the page needs in order not to say that no rule of that area applies."""
    rules = (
        _rule(1, SUB_A, MARK_A, interval_days=20),
        _rule(2, SUB_A, MARK_A, area="eu", interval_days=50, applies_to=ADULT_BAND),
    )
    protocol = _protocol(_take(0, SUB_A, phase="maintenance"))
    unknown = _panel(protocol, rules=rules, person=Person())
    assert _by_area(unknown) == [("us", 20, True)]
    fields = [g.profile_field for g in _gaps(unknown, "missing_profile_field")]
    assert fields == ["date_of_birth"]
    excluded = _panel(protocol, rules=rules, person=Person(age_years=50))
    assert _by_area(excluded) == [("us", 20, True)]
    assert _gaps(excluded, "missing_profile_field") == []


def test_the_safety_core_has_a_rule_for_each_area_too():
    rules = (
        _rule(1, None, MARK_A, area="cn", interval_days=40),
        _rule(2, None, MARK_A, interval_days=50),
    )
    found = _panel(_protocol(), rules=rules)
    assert _by_area(found) == [("us", 50, True), ("cn", 40, True)]


# scenario: measurement-planning::a-contested-rule-is-not-used
def test_a_contested_rule_of_one_area_does_not_hide_the_rule_of_another():
    found = _panel(
        _protocol(_take(0, SUB_A, phase="maintenance")),
        rules=(_rule(1, SUB_A, MARK_A, interval_days=60),),
        contested=(
            ContestedRule(SUB_A, MARK_A, "cn", "Doubt."),
            ContestedRule(SUB_A, MARK_A, "eu", "Doubt."),
        ),
    )
    assert _by_area(found) == [("us", 60, True)]
    assert [gap.area for gap in _gaps(found, "rule_contested")] == ["eu", "cn"]


def _shuffled(inputs: PlanInputs, rng: random.Random) -> PlanInputs:
    def mix(rows: tuple[Any, ...]) -> tuple[Any, ...]:
        return tuple(rng.sample(rows, len(rows)))

    protocols = tuple(
        replace(
            protocol,
            interventions=mix(
                tuple(
                    replace(i, ingredients=mix(i.ingredients))
                    for i in protocol.interventions
                )
            ),
            measures=mix(protocol.measures),
        )
        for protocol in inputs.protocols
    )
    return PlanInputs(
        mix(protocols),
        mix(inputs.analytes),
        mix(inputs.rules),
        mix(inputs.contested),
        inputs.person,
    )


def test_the_order_of_the_inputs_changes_nothing():
    everything = PlanInputs(
        protocols=(
            _protocol(
                _take(0, SUB_A),
                Intervention(1, "Product P", ingredients=(SUB_A, SUB_B, SUB_C)),
                _take(2, None),
                _take(3, None),
                measures=(
                    Measure(0, "0000-B", "efficacy"),
                    Measure(1, "0000-B", "efficacy"),
                    Measure(2, "0000-Y", "safety"),
                    Measure(3, "0000-Z", "safety"),
                ),
            ),
            _protocol(_take(0, SUB_A, phase="maintenance"), id_=2, state="paused"),
        ),
        analytes=(MARK_A, MARK_B, MARK_C),
        rules=(
            _rule(1, SUB_A, MARK_A, interval_days_start=5),
            _rule(2, SUB_A, MARK_A, interval_days=9, applies_to=ADULT_BAND),
            _rule(3, SUB_A, MARK_B, applies_to=AppliesTo(sex="F")),
            _rule(4, None, MARK_A, interval_days=9),
            _rule(5, SUB_A, MARK_A, area="none", interval_days=8),
            _rule(6, SUB_A, MARK_A, area="eu", interval_days=7),
        ),
        contested=(
            ContestedRule(SUB_B, MARK_A, "us", "D", AppliesTo(age_min_years=0)),
            ContestedRule(SUB_B, MARK_A, "us", "D"),
            ContestedRule(SUB_B, MARK_A, "cn", "D"),
            ContestedRule(SUB_B, MARK_A, "eu", "D"),
            ContestedRule(SUB_B, MARK_A, "us", "D", AppliesTo(sex="F")),
        ),
    )
    expected = compute_panel(everything)
    seen = {gap.code for gap in expected.gaps}
    assert seen == set(engine.GAPS) - {
        "no_safety_rules",
        "no_safety_core",
        "no_rule_for_person",
    }
    rng = random.Random(7)
    for _ in range(50):
        assert compute_panel(_shuffled(everything, rng)) == expected
    assert astuple(compute_panel(everything)) == astuple(expected)

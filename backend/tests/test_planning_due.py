# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Due dates and statuses (M05 b4 part 1, design 3.5; MVP 1 design 3). No database: a query
fails the test. Every name, code, interval and source is invented. Days are counted from
DAY."""

import random
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from planning import due as engine
from planning.due import DuePlan, compute_due
from planning.inputs import (
    Analyte,
    Catalog,
    DueInputs,
    PlanInputs,
    ProtocolHistory,
    Result,
    Review,
    Rule,
    Source,
    Substance,
    protocol_in_effect,
)
from planning.panel import Panel, compute_panel
from protocols.models import ProtocolVersion

DAY = date(2026, 3, 2)
SUB_A, SUB_B = Substance(1, "Substance A"), Substance(2, "Substance B")
MARK_A, MARK_B = Analyte("0000-A", "Marker A"), Analyte("0000-B", "Marker B")
SOURCE = Source("Invented source", "0", "none", "https://example.invalid/", DAY)
REVIEW = Review("invented-tool", DAY, "confirmed", "Invented review.")
CATALOG = Catalog({1: SUB_A, 2: SUB_B}, {})
TAKE_A = {"name": "Substance A", "substance_id": 1, "phase": "maintenance"}
TAKE_B = {"name": "Substance B", "substance_id": 2, "phase": "maintenance"}


def _day(offset: int) -> date:
    return DAY + timedelta(days=offset)


def _rule(id_: int, substance: Substance | None, days: int | None, **over: Any) -> Rule:
    given: dict[str, Any] = {
        "analyte": MARK_A,
        "area": "us",
        "interval_days": days,
        "active_since": _day(-500),
        "first_active_on": _day(-500),
        **over,
    }
    return Rule(
        id=id_,
        substance=substance,
        reason="Invented reason",
        quote="Invented quotation",
        origin="person",
        source=SOURCE,
        review=REVIEW,
        **given,
    )


def _measure(purpose: str, days: int | None = None, **over: Any) -> dict[str, Any]:
    interval = {} if days is None else {"interval_days": days}
    return {"loinc_code": "0000-A", "purpose": purpose, **interval, **over}


type Row = tuple[int, str, list[dict[str, Any]]]


def _history(
    *rows: Row, id_: int = 1, since: int | None = None, tracked: int = -500
) -> ProtocolHistory:
    """A version for each (offset, state, interventions and measures together)."""
    versions = [
        ProtocolVersion(
            number=number,
            created_at=datetime(2026, 3, 2, 12, tzinfo=UTC) + timedelta(days=offset),
            snapshot={
                "state": state,
                "interventions": [i for i in items if "name" in i],
                "measures": [i for i in items if "purpose" in i],
            },
        )
        for number, (offset, state, items) in enumerate(rows, start=1)
    ]
    in_effect = None if since is None else _day(since)
    return ProtocolHistory(id_, versions, in_effect, _day(tracked))


def _result(offset: int | None, **over: Any) -> Result:
    given = {"report_id": 1, "validation_state": "user_confirmed", **over}
    collected = None if offset is None else _day(offset)
    return Result(loinc_code="0000-A", collected_on=collected, **given)


@dataclass(frozen=True)
class Case:
    histories: tuple[ProtocolHistory, ...]
    rules: tuple[Rule, ...] = ()
    results: tuple[Result, ...] = ()
    window: int = 0

    def panel(self, offset: int) -> Panel:
        found = (
            protocol_in_effect(
                h.id, h.versions, h.in_effect_since, _day(offset), CATALOG
            )
            for h in self.histories
        )
        protocols = tuple(p for p in found if p is not None)
        return compute_panel(PlanInputs(protocols, (MARK_A, MARK_B), self.rules))

    def plan(self, offset: int) -> DuePlan:
        inputs = DueInputs(_day(offset), self.histories, self.results, self.window)
        return compute_due(self.panel(offset), inputs)

    def seen(self, offset: int) -> tuple[str, int | None, int]:
        """(status, due day, days overdue) of the only analyte."""
        [item] = self.plan(offset).items
        due = None if item.due_on is None else (item.due_on - DAY).days
        return item.status, due, item.days_overdue

    def gaps(self, offset: int) -> list[str]:
        return [gap.code for gap in self.plan(offset).gaps]


def _case(*items: dict[str, Any], **over: Any) -> Case:
    """One protocol, active from DAY."""
    return Case((_history((0, "active", list(items))),), **over)


# scenario: measurement-planning::titration-cadence
def test_a_test_comes_back_sooner_in_titration_than_in_maintenance():
    rule = _rule(1, SUB_A, 40, interval_days_start=10)
    for phase, due in (("initiation", 10), ("titration", 10), ("maintenance", 40)):
        case = _case({**TAKE_A, "phase": phase}, rules=(rule,), results=(_result(0),))
        assert case.seen(5) == ("planned", due, 0)


# scenario: measurement-planning::no-stored-interval-no-due-date
@pytest.mark.parametrize("results", [(), (_result(0),)])
def test_without_an_interval_for_the_phase_there_is_no_date(results):
    rule = _rule(1, SUB_A, None, interval_days_start=10)
    case = _case(TAKE_A, rules=(rule,), results=results)
    assert case.seen(300) == ("no_date", None, 0)
    assert "no_interval" in [gap.code for gap in case.panel(300).gaps]


# scenario: measurement-planning::phase-not-declared
def test_without_a_phase_the_shorter_interval_gives_the_date():
    item = {"name": "Substance A", "substance_id": 1}
    rule = _rule(1, SUB_A, 40, interval_days_start=10)
    case = _case(item, rules=(rule,), results=(_result(0),))
    assert case.seen(5) == ("planned", 10, 0)
    [gap] = [gap for gap in case.panel(5).gaps if gap.code == "no_phase"]
    assert [(i.protocol_id, i.name) for i in gap.interventions] == [(1, "Substance A")]


def test_the_due_day_is_not_overdue_and_the_next_one_is_by_one():
    rules = (_rule(1, SUB_A, 10),)
    case = _case(TAKE_A, rules=rules, results=(_result(0),), window=3)
    assert [case.seen(i) for i in (6, 7, 9, 10, 11, 12)] == [
        ("planned", 10, 0),
        ("coming_up", 10, 0),
        ("coming_up", 10, 0),
        ("due", 10, 0),
        ("overdue", 10, 1),
        ("overdue", 10, 2),
    ]


# scenario: measurement-planning::overdue-pauses-with-the-protocol
# scenario: protocols::pausing-stops-overdue-accrual
# (that a pause is a change event is tested with the protocols, test_protocols.py)
def test_no_overdue_day_is_added_during_a_pause():
    items = [TAKE_A]
    history = _history((0, "active", items), (14, "paused", items))
    case = Case((history,), (_rule(1, SUB_A, 10),), (_result(0),))
    assert case.seen(13) == ("overdue", 10, 3)
    assert [case.seen(i) for i in (14, 15, 200)] == [("paused", 10, 3)] * 3


# scenario: measurement-planning::overdue-goes-on-after-a-resume
def test_after_a_resume_the_count_goes_on_from_where_it_stood():
    items = [TAKE_A]
    rows = ((0, "active", items), (14, "paused", items), (34, "active", items))
    case = Case((_history(*rows),), (_rule(1, SUB_A, 10),), (_result(0),))
    assert [case.seen(i) for i in (33, 34, 35)] == [
        ("paused", 10, 3),
        ("overdue", 10, 4),
        ("overdue", 10, 5),
    ]


def test_a_due_day_inside_a_pause_counts_from_the_resume():
    items = [TAKE_A]
    rows = ((0, "active", items), (8, "paused", items), (20, "active", items))
    case = Case((_history(*rows),), (_rule(1, SUB_A, 10),), (_result(0),))
    assert case.seen(10) == ("paused", 10, 0)
    assert case.seen(20) == ("overdue", 10, 1)


# scenario: measurement-planning::never-measured-counts-from-the-start-of-tracking
def test_a_marker_never_measured_is_to_do_now_and_never_overdue():
    history = _history((0, "active", [TAKE_A]), since=-900, tracked=0)
    case = Case((history,), (_rule(1, SUB_A, 10),))
    for offset in (0, 1, 11, 400):
        assert case.seen(offset) == ("to_do_now", 0, 0)
        [row] = case.plan(offset).items[0].reasons
        assert row.reason.intervention is not None
        assert row.reason.intervention.name == "Substance A"
        assert row.days_active == 901 + offset


# scenario: measurement-planning::a-dose-change-does-not-reset-a-marker-never-measured
def test_a_change_of_dose_schedule_or_phase_moves_no_start():
    changed = {**TAKE_A, "amount": "2", "schedule": "x", "phase": "titration"}
    history = _history((0, "active", [TAKE_A]), (20, "active", [TAKE_B, changed]))
    rule = _rule(1, SUB_A, 10, interval_days_start=5)
    case = Case((history,), (rule,))
    assert case.seen(19) == case.seen(20) == case.seen(90) == ("to_do_now", 0, 0)


def test_a_reason_starts_on_the_latest_of_its_three_days():
    history = _history((0, "active", [TAKE_B]), (5, "active", [TAKE_A]), tracked=2)
    for first_active, start in ((-500, 5), (5, 5), (8, 8)):
        # A new version of the rule, active from day 9, moves nothing.
        rule = _rule(
            1, SUB_A, 10, first_active_on=_day(first_active), active_since=_day(9)
        )
        assert Case((history,), (rule,)).seen(20) == ("to_do_now", start, 0)
    core = Case((history,), (_rule(1, None, 10),))
    assert core.seen(20) == ("to_do_now", 2, 0)


def test_an_old_result_never_makes_a_test_due_before_its_start():
    case = _case(TAKE_A, rules=(_rule(1, SUB_A, 10),), results=(_result(-300),))
    assert case.seen(0) == ("due", 0, 0)
    assert case.seen(1) == ("overdue", 0, 1)


# scenario: measurement-planning::an-optional-measure-is-late-not-a-safety-signal
@pytest.mark.parametrize(
    ("measure", "status"),
    [
        (_measure("safety", 10, optional=True), "late"),
        (_measure("efficacy", 10), "late"),
        (_measure("safety", 10), "overdue"),
    ],
)
def test_only_a_safety_reason_is_overdue(measure, status):
    case = _case(measure, results=(_result(0),))
    assert case.seen(10) == ("due", 10, 0)
    assert case.seen(14) == (status, 10, 4)


# scenario: measurement-planning::a-baseline-never-measured-says-since-when
def test_a_baseline_is_asked_once_and_says_since_when():
    items = [_measure("baseline", 10)]
    history = _history((0, "active", items), (30, "paused", items))
    case = Case((history,))
    assert case.seen(0) == case.seen(25) == ("to_do_now", 0, 0)
    assert case.seen(30) == ("paused", 0, 0)
    measured = replace(case, results=(_result(-3),))
    assert measured.seen(25) == measured.seen(30) == ("done", None, 0)


# scenario: measurement-planning::a-new-result-moves-the-next-due-date
def test_a_new_result_moves_the_due_date():
    case = _case(TAKE_A, rules=(_rule(1, SUB_A, 10),), results=(_result(0),))
    assert case.seen(15) == ("overdue", 10, 5)
    after = replace(case, results=(_result(15, report_id=2), _result(0)))
    assert after.seen(15) == ("planned", 25, 0)
    # A result dated after the stated day is not used yet.
    assert after.seen(14) == ("overdue", 10, 4)


# scenario: measurement-planning::a-disputed-or-retracted-result-does-not-count
@pytest.mark.parametrize("state", ["disputed", "retracted"])
def test_a_disputed_or_retracted_result_is_as_no_result(state):
    refused = _result(5, validation_state=state, getbased_flag="ai_read")
    undated = _result(None, validation_state=state)
    case = _case(TAKE_A, rules=(_rule(1, SUB_A, 10),), results=(refused, undated))
    assert case.seen(6) == ("to_do_now", 0, 0)
    assert case.plan(6).items[0].last_result is None
    assert case.gaps(6) == []
    before = replace(case, results=(refused, _result(1, report_id=2)))
    assert before.seen(6) == ("planned", 11, 0)


# scenario: measurement-planning::a-result-without-a-date-is-named
def test_a_result_without_a_date_moves_nothing_and_is_named():
    case = _case(
        TAKE_A,
        rules=(_rule(1, SUB_A, 10),),
        results=(_result(None), _result(None, report_id=2)),
    )
    assert case.seen(6) == ("to_do_now", 0, 0)
    [gap] = case.plan(6).gaps
    assert (gap.code, gap.analyte) == ("undated_result", MARK_A)
    dated = replace(case, results=(*case.results, _result(3)))
    assert dated.seen(6) == ("planned", 13, 0)
    assert dated.gaps(6) == ["undated_result"]


# scenario: measurement-planning::an-unconfirmed-imported-result-is-named
def test_an_unconfirmed_import_counts_and_is_named():
    imported = _result(
        None,
        entry_date=_day(8),
        report_id=7,
        validation_state="entered",
        getbased_flag="ai_read",
    )
    case = _case(TAKE_A, rules=(_rule(1, SUB_A, 10),), results=(_result(0), imported))
    assert case.seen(12) == ("planned", 18, 0)
    [gap] = case.plan(12).gaps
    assert (gap.code, gap.analyte) == ("unconfirmed_result", MARK_A)
    assert gap.result is not None
    assert (gap.result.day, gap.result.getbased_flag) == (_day(8), "ai_read")
    assert gap.result.report_id == 7

    confirmed = replace(imported, validation_state="user_confirmed")
    assert replace(case, results=(confirmed,)).gaps(12) == []
    disputed = replace(imported, validation_state="disputed")
    alone = replace(case, results=(disputed,))
    assert (alone.seen(12), alone.gaps(12)) == (("to_do_now", 0, 0), [])
    earlier = replace(case, results=(_result(0), disputed))
    assert (earlier.seen(12), earlier.gaps(12)) == (("overdue", 10, 2), [])


@pytest.mark.parametrize("flag", ["may_be_ai_read", "origin_not_shown"])
def test_an_unconfirmed_import_is_named_also_when_the_test_is_done(flag):
    result = _result(1, validation_state="entered", getbased_flag=flag)
    case = _case(_measure("baseline"), results=(result,))
    assert case.seen(5) == ("done", None, 0)
    assert case.gaps(5) == ["unconfirmed_result"]
    typed = replace(result, getbased_flag=None)
    assert replace(case, results=(typed,)).gaps(5) == []


def test_the_date_of_a_result_is_collection_then_entry_then_report():
    result = _result(1, entry_date=_day(2), reported_on=_day(3))
    assert result.day == _day(1)
    assert replace(result, collected_on=None).day == _day(2)
    assert replace(result, collected_on=None, entry_date=None).day == _day(3)


def test_of_two_results_of_one_day_a_confirmed_one_is_used():
    confirmed = _result(1, report_id=1)
    verified = _result(1, report_id=2, validation_state="source_verified")
    flagged = _result(
        1, report_id=3, validation_state="entered", getbased_flag="ai_read"
    )
    typed = _result(1, report_id=4, validation_state="entered")
    ranked = [confirmed, verified, flagged, typed]
    for position, expected in enumerate(ranked):
        for results in (ranked[position:], ranked[position:][::-1]):
            case = _case(_measure("baseline"), results=tuple(results))
            assert case.plan(5).items[0].last_result == expected


def test_overdue_puts_the_reason_with_the_most_days_first_and_keeps_the_others():
    rules = (_rule(1, None, 30), _rule(2, SUB_A, 10), _rule(3, SUB_B, 20))
    items = (TAKE_A, TAKE_B, _measure("efficacy", 5), _measure("baseline"))
    [item] = _case(*items, rules=rules, results=(_result(0),)).plan(25).items
    rows = [(r.reason.code, r.status, r.days_overdue) for r in item.reasons]
    assert rows == [
        ("safety_rule", "overdue", 15),
        ("safety_rule", "overdue", 5),
        ("declared_efficacy", "late", 20),
        ("safety_core", "planned", 0),
        ("baseline", "done", 0),
    ]
    assert item.reasons[0].reason.substance == SUB_A
    assert (item.status, item.due_on, item.days_overdue) == ("overdue", _day(10), 15)


def test_the_safety_core_counts_each_day_with_an_active_protocol_once():
    histories = (
        _history((0, "active", []), (14, "completed", []), id_=1),
        _history((2, "active", []), (12, "paused", []), (18, "active", []), id_=2),
    )
    case = Case(histories, (_rule(1, None, 10),), (_result(0),))
    # Protocol 1 gives days 11 to 13, also once completed; protocol 2 day 11, then 18.
    assert [case.seen(i) for i in (13, 15, 18, 19)] == [
        ("overdue", 10, 3),
        ("paused", 10, 3),
        ("overdue", 10, 4),
        ("overdue", 10, 5),
    ]
    never = replace(case, results=())
    assert never.seen(13) == ("to_do_now", 0, 0)
    assert never.seen(19) == ("to_do_now", 2, 0)


def _with_paused(*active: dict[str, Any], paused: dict[str, Any]) -> tuple[Any, ...]:
    return (
        _history((0, "active", list(active)), id_=1),
        _history((0, "active", [paused]), (1, "paused", [paused]), id_=2),
    )


MEASURED = (_result(0),)
# On day 20, with one result on day 0 unless stated, and a window of 5 days. Each case
# holds a reason for the first status and one for the second.
NEIGHBOURS = {
    ("overdue", "late"): _case(
        _measure("safety", 19), _measure("efficacy", 5), results=MEASURED
    ),
    ("to_do_now", "due"): Case(
        (_history((20, "active", [_measure("safety", 9)])),),
    ),
    ("due", "coming_up"): _case(
        _measure("efficacy", 20), _measure("safety", 21), results=MEASURED
    ),
    ("coming_up", "planned"): _case(
        _measure("efficacy", 25), _measure("safety", 26), results=MEASURED
    ),
    ("planned", "paused"): Case(
        _with_paused(_measure("efficacy", 90), paused=_measure("safety", 9)),
        results=MEASURED,
    ),
    ("paused", "no_date"): Case(
        _with_paused(_measure("safety"), paused=_measure("efficacy", 90)),
        results=MEASURED,
    ),
    ("no_date", "done"): _case(
        _measure("baseline"), _measure("efficacy"), results=MEASURED
    ),
}


@pytest.mark.parametrize("pair", NEIGHBOURS, ids="-".join)
def test_of_two_neighbouring_statuses_the_first_one_wins(pair):
    [item] = replace(NEIGHBOURS[pair], window=5).plan(20).items
    assert item.status == pair[0]
    if pair != ("to_do_now", "due"):
        assert tuple(row.status for row in item.reasons) == pair
    else:
        # One reason meets both: never measured, and its date is the stated day.
        assert item.due_on == _day(20)


def test_late_and_to_do_now_are_told_apart_by_a_result():
    """The one neighbouring pair that no analyte can meet at once."""
    never = _case(_measure("efficacy", 5))
    assert never.seen(20) == ("to_do_now", 0, 0)
    assert replace(never, results=MEASURED).seen(20) == ("late", 5, 15)
    assert engine.STATUSES.index("late") + 1 == engine.STATUSES.index("to_do_now")


def test_done_is_the_last_status_and_all_nine_are_in_the_order_of_the_design():
    assert engine.STATUSES == (
        "overdue",
        "late",
        "to_do_now",
        "due",
        "coming_up",
        "planned",
        "paused",
        "no_date",
        "done",
    )


def test_a_paused_protocol_does_not_hide_a_test_to_do_in_an_active_one():
    histories = _with_paused(_measure("safety", 9), paused=_measure("efficacy", 9))
    assert Case(histories).seen(20) == ("to_do_now", 0, 0)
    assert Case(histories[1:]).seen(20) == ("paused", 0, 0)


def test_a_reason_that_starts_after_the_stated_day_is_planned():
    rule = _rule(1, SUB_A, 10, first_active_on=_day(6))
    case = _case(TAKE_A, rules=(rule,), window=2)
    assert [case.seen(i)[0] for i in (3, 4, 6, 7)] == [
        "planned",
        "coming_up",
        "to_do_now",
        "to_do_now",
    ]


def test_a_panel_of_another_day_is_refused():
    history = _history((0, "active", [_measure("safety", 9)]), (5, "active", []))
    case = Case((history,))
    inputs = DueInputs(_day(6), case.histories)
    with pytest.raises(ValueError, match="same day"):
        compute_due(case.panel(1), inputs)


def test_the_order_of_the_inputs_changes_nothing():
    case = Case(
        histories=(
            _history((0, "active", [TAKE_A, TAKE_B, _measure("efficacy", 7)]), id_=1),
            _history((3, "active", [TAKE_A, _measure("baseline")]), id_=2),
            _history((0, "active", [TAKE_B]), (9, "completed", []), id_=3),
        ),
        rules=(
            _rule(1, SUB_A, 10),
            _rule(2, SUB_B, 10),
            _rule(3, None, 10),
            _rule(4, SUB_B, 5, analyte=MARK_B),
        ),
        results=(
            _result(1, report_id=1, validation_state="entered"),
            _result(1, report_id=2, validation_state="entered", getbased_flag="x"),
            _result(1, report_id=3, validation_state="entered", getbased_flag="x"),
            _result(None, report_id=4),
            replace(_result(None, report_id=5), loinc_code="0000-B"),
        ),
    )
    expected = case.plan(20)
    assert [i.status for i in expected.items] == ["overdue", "to_do_now"]
    assert [(g.code, g.analyte.loinc_code) for g in expected.gaps] == [
        ("undated_result", "0000-A"),
        ("undated_result", "0000-B"),
        ("unconfirmed_result", "0000-A"),
    ]
    rng = random.Random(7)
    for _ in range(50):
        mixed = Case(
            *(
                tuple(rng.sample(rows, len(rows)))
                for rows in (case.histories, case.rules, case.results)
            )
        )
        assert mixed.plan(20) == expected

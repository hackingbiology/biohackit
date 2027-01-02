# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Rules and preparations from a file (M05 b2 part 1). Every name, code, number, text and
source is invented; the day of loading is DAY."""

import json
import re
from datetime import date, time
from pathlib import Path
from typing import Any

import pytest
from django.db import transaction
from django.utils import timezone
from rest_framework.test import APIClient

import planning
from accounts.models import User
from catalog.models import CatalogSource, Category, Entry
from core.models import Biomarker
from planning.models import PreparationRequirement, RuleArea, SafetyRule
from planning.seed_rules import (
    PREPARATION,
    RULE,
    ParsedRow,
    parse_row,
    proposal_problem,
    store_row,
)
from substances.models import Substance
from terminology.models import Source
from terminology.seed_loader import SeedError
from tests.reviewed import reviewed_conversion_fields
from tests.test_planning_inputs import (
    DAY,
    NOON,
    marker,
    person,
    protocol,
    source,
    substance,
    take,
)

QUOTE = "From 41 to 52 years, test Marker B every 2 weeks at first, then every 5 to 7 months."
TEXT = f"INVENTED TEXT of Substance A.\n{QUOTE}\nIt ends here."
START = {"number": "2", "to": None, "unit": "weeks"}
LATER = {"number": "5", "to": "7", "unit": "months"}
OWN_RULE: dict[str, Any] = {
    "substance": "substance-a",
    "biomarker": "0000-A",
    "reason": "INVENTED REASON",
    "interval_start": None,
    "interval": LATER,
    "age_from": None,
    "age_from_included": None,
    "age_to": None,
    "age_to_included": None,
    "sex": None,
    "area": "us",
    "quote": QUOTE,
}
FROM_41 = {"age_from": "41", "age_from_included": True}
TO_52 = {"age_to": "52", "age_to_included": False}

PREPARATION_QUOTE = "INVENTED: stop Substance A, and come between 7:00 and 09:30."
OWN_PREPARATION: dict[str, Any] = {
    "substance": None,
    "biomarker": "0000-A",
    "kind": "instruction",
    "window_start": None,
    "window_end": None,
    "text": "come between 7:00 and 09:30",
    "quote": PREPARATION_QUOTE,
}
WINDOW = {"kind": "time_window", "window_start": "7:00", "window_end": "09:30"}
WASHOUT = {"kind": "washout", "substance": "substance-a", "text": "stop Substance A"}

CONTESTED = {"review_verdict": "contested", "review_text": "INVENTED DOUBT"}
KEPT = {
    **CONTESTED,
    "resolved_by": "Test Person",
    "resolved_on": "2026-01-03",
    "resolution": "kept",
}
DROPPED = {**KEPT, "resolution": "dropped"}


def _whole(own: dict[str, Any], **over: Any) -> dict[str, Any]:
    return {**reviewed_conversion_fields(), **own, **over}


def _parsed(model: str, **over: Any) -> ParsedRow:
    own = OWN_RULE if model == RULE else OWN_PREPARATION
    row = parse_row(model, _whole(own, **over))
    assert isinstance(row, ParsedRow), row
    return row


# --- before the review ------------------------------------------------------------------ #


# Nothing, a word, a national source of another country (invented code), a list.
NO_AREA = (None, "", "US", "European Union", "zz", ["us"])
RULE_REFUSED: list[tuple[dict[str, Any], str]] = [
    ({"interval": {**LATER, "number": "3"}}, "fields.interval:"),
    ({"interval": {**LATER, "to": None}}, "fields.interval:"),
    ({"interval": {"number": "7", "to": None, "unit": "months"}}, "fields.interval:"),
    ({"interval": {"number": "2", "to": None, "unit": "months"}}, "fields.interval:"),
    ({"interval_start": {**START, "number": "5"}}, "fields.interval_start:"),
    ({"interval": {"number": None, "to": None, "unit": "yearly"}}, "fields.interval:"),
    ({"interval": 150}, "fields.interval:"),
    ({"interval_start": LATER, "interval": START}, "fields.interval_start"),
    ({"interval_start": START, "substance": None}, "fields.interval_start"),
    (
        {
            "interval": {"number": "99", "to": None, "unit": "years"},
            "quote": "every 99 years",
        },
        "fields.interval",
    ),
    ({**FROM_41, "age_from": "42"}, "fields.age_from:"),
    ({**FROM_41, "age_from_included": None}, "fields.age_from_included"),
    ({"sex": "N"}, "fields.sex"),
    ({"sex": "Q"}, "fields.sex"),
    ({"sex": ""}, "fields.sex"),
    *(({"area": area}, "fields.area must be one of") for area in NO_AREA),
    ({"reason": " \n"}, "fields.reason"),
    ({"reason": None}, "fields.reason"),
    ({"biomarker": ""}, "fields.biomarker"),
    ({"biomarker": None}, "fields.biomarker"),
    ({"substance": " "}, "fields.substance"),
    ({"substance": 1}, "fields.substance"),
    ({"quote": ""}, "fields.quote"),
    ({"quote": None}, "fields.quote"),
    ({"interval_days": 150}, "interval_days"),
]
PREPARATION_REFUSED: list[tuple[dict[str, Any], str]] = [
    ({"kind": "other"}, "fields.kind"),
    ({"kind": None}, "fields.kind"),
    ({"text": ""}, "fields.text"),
    ({"text": "come between 7:00 and 10:30"}, "fields.text"),
    ({"substance": "substance-a"}, "fields.substance"),
    ({**WASHOUT, "substance": None}, "fields.substance"),
    ({"window_start": "7:00"}, "fields.window_start"),
    ({"window_end": "09:30"}, "fields.window_end"),
    ({**WINDOW, "window_end": None}, "fields.window_end"),
    ({**WINDOW, "window_start": "07:00"}, "fields.window_start"),
    ({**WINDOW, "window_start": "24:00"}, "fields.window_start"),
    ({**WINDOW, "window_end": "9:30"}, "fields.window_end"),  # part of "09:30"
    ({**WINDOW, "window_start": "09:30", "window_end": "7:00"}, "fields.window_start"),
    ({**WINDOW, "window_start": "7:00", "window_end": "7:00"}, "fields.window_start"),
    (
        {
            **WINDOW,
            "text": "come",
            "quote": "come between 7:00 and 09:30 p.m.",
        },
        "fields.window_start: the quotation uses am or pm",
    ),
    *(
        (
            {
                "kind": "time_window",
                "window_start": "2:00",
                "window_end": "4:00",
                "text": quote,
                "quote": quote,
            },
            "or names a part of the day",
        )
        for quote in (
            "虚构：下午2：00至4：00",
            "虚构：晚2:00至4:00",
            "come between 2:00 and 4:00 in the afternoon",
            "come at night, between 2:00 and 4:00",
        )
    ),
    ({"reason": "INVENTED"}, "reason"),
]
REFUSED = [
    *((RULE, OWN_RULE, *case) for case in RULE_REFUSED),
    *((PREPARATION, OWN_PREPARATION, *case) for case in PREPARATION_REFUSED),
]


# scenario: measurement-planning::an-interval-that-is-not-in-the-quotation-is-refused
@pytest.mark.parametrize(("model", "own", "over", "named"), REFUSED)
def test_a_proposal_is_refused_before_its_review(
    model: str, own: dict[str, Any], over: dict[str, Any], named: str
) -> None:
    """The text holds each quotation, so the refusal is never about that. The whole row
    gives the same message with a review that would be refused too."""
    fields = {**own, **over}
    problem = proposal_problem(model, fields, str(fields["quote"]))
    assert problem is not None
    assert named in problem
    broken_review = {"review_verdict": "maybe", "reviewed_on": None, "origin": None}
    assert parse_row(model, {**_whole(own, **over), **broken_review}) == problem


# scenario: terminology-reference-data::a-quotation-that-is-not-in-the-source-is-refused
def test_a_proposal_whose_quotation_is_not_in_the_text_is_refused() -> None:
    assert proposal_problem(RULE, OWN_RULE, TEXT) is None
    spaced = {**OWN_RULE, "quote": QUOTE.replace(" ", " \n ")}
    assert proposal_problem(RULE, spaced, TEXT) is None
    other = {**OWN_RULE, "quote": QUOTE.replace("at first", "at last")}
    problem = proposal_problem(RULE, other, TEXT)
    assert problem == "fields.quote is not in the text of the source, word for word"


# scenario: measurement-planning::a-rule-without-an-area-is-refused
def test_a_rule_names_its_area() -> None:
    for area in NO_AREA:
        problem = parse_row(RULE, _whole(OWN_RULE, area=area))
        assert problem == ("fields.area must be one of us, eu, cn, international, none")
    for area in RuleArea.values:
        assert _parsed(RULE, area=area).columns["area"] == area
    assert "area" in str(parse_row(PREPARATION, _whole(OWN_PREPARATION, area="us")))


def test_a_proposal_holds_no_review_field() -> None:
    problem = proposal_problem(RULE, _whole(OWN_RULE), TEXT)
    assert problem is not None
    assert "review_verdict" in problem


@pytest.mark.parametrize("name", sorted(_whole(OWN_RULE)))
def test_a_rule_without_one_of_its_fields_is_refused(name: str) -> None:
    fields = _whole(OWN_RULE)
    del fields[name]
    assert parse_row(RULE, fields) == f"unknown or missing fields: {name}"


def test_what_is_not_a_row_is_refused() -> None:
    assert parse_row("other", {}) == "unknown model 'other'"
    assert parse_row(RULE, None) == "missing fields"


@pytest.mark.parametrize(
    "over",
    [
        {"review_verdict": "maybe"},
        {"review_text": " "},
        {"origin": None},
        {"reviewed_on": None},
        {"text_sha256": "0"},
        {"resolution": "kept"},
    ],
)
def test_a_row_without_a_whole_review_is_refused(over: dict[str, Any]) -> None:
    assert isinstance(parse_row(RULE, _whole(OWN_RULE, **over)), str)


# --- what is accepted ------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("over", "stored"),
    [
        ({}, (None, 150, None, None, None)),
        ({"interval": None}, (None, None, None, None, None)),
        ({"interval_start": START}, (14, 150, None, None, None)),
        ({"interval_start": START, "interval": None}, (14, None, None, None, None)),
        ({"interval_start": START, "interval": START}, (14, 14, None, None, None)),
        ({"substance": None}, (None, 150, None, None, None)),
        ({**FROM_41, **TO_52, "sex": "F"}, (None, 150, 41, 52, "F")),
    ],
)
def test_the_columns_of_a_rule(over: dict[str, Any], stored: tuple[Any, ...]) -> None:
    columns = _parsed(RULE, **over).columns
    assert tuple(columns.values())[1:-1] == stored
    assert columns["area"] == "us"
    assert columns["reason"] == "INVENTED REASON"


@pytest.mark.parametrize(
    ("over", "window"),
    [
        *(({"kind": k}, (None, None)) for k in ("fasting", "not_fasting")),
        ({}, (None, None)),
        (WASHOUT, (None, None)),
        (WINDOW, (time(7), time(9, 30))),
        (
            {**WINDOW, "quote": f"Fast overnight. {PREPARATION_QUOTE}"},
            (time(7), time(9, 30)),
        ),
        (
            {**WINDOW, "text": "虚构", "quote": "虚构：7：00至09：30"},
            (time(7), time(9, 30)),
        ),
    ],
)
def test_the_columns_of_a_preparation(
    over: dict[str, Any], window: tuple[time | None, time | None]
) -> None:
    columns = _parsed(PREPARATION, **over).columns
    assert (columns["window_start"], columns["window_end"]) == window


def test_the_example_of_the_document_is_accepted() -> None:
    document = Path(planning.__file__).with_name("SEED-FORMAT.md")
    found = re.search(r"```json\n(.*?)```", document.read_text("utf-8"), re.DOTALL)
    assert found is not None
    rows = json.loads(found[1])["rows"]
    parsed = [parse_row(row["model"], row["fields"]) for row in rows]
    first, second = parsed
    assert isinstance(first, ParsedRow) and isinstance(second, ParsedRow)
    assert list(first.columns.values())[1:5] == [14, 150, 41, 53]
    assert first.columns["area"] == "us"
    assert (first.usable, second.usable) == (True, False)


# --- the storing ------------------------------------------------------------------------ #


@pytest.fixture
def stored(db: None, monkeypatch: pytest.MonkeyPatch) -> Substance:
    """Marker 0000-A, and the live entry `substance-a` linked to Substance A."""
    monkeypatch.setattr(timezone, "now", lambda: NOON)
    marker()
    publisher = CatalogSource.objects.create(key="evipedia", name="INVENTED CATALOG")
    category = Category.objects.create(source=publisher, key="invented")
    sub_a = substance()
    Entry.objects.create(
        source=publisher,
        slug="substance-a",
        name="Substance A",
        kind="substance",
        category=category,
        substance=sub_a,
    )
    return sub_a


def _store(model: str = RULE, **over: Any) -> bool:
    return store_row(_parsed(model, **over), source(), "invented.json row 0")


def _refusal(model: str = RULE, **over: Any) -> str:
    with pytest.raises(SeedError) as refusal:
        _store(model, **over)
    assert str(refusal.value).startswith("invented.json row 0: ")
    return str(refusal.value)


@pytest.mark.parametrize(
    ("review", "since"), [({}, DAY), (KEPT, DAY), (CONTESTED, None), (DROPPED, None)]
)
@pytest.mark.parametrize("model", [RULE, PREPARATION])
def test_only_a_usable_row_is_in_use(
    stored: Substance, model: str, review: dict[str, Any], since: date | None
) -> None:
    table: Any = SafetyRule if model == RULE else PreparationRequirement
    assert _store(model, **review) is True
    before = list(table.objects.values())
    [row] = before
    assert row["active_since"] == since
    if model == RULE:
        assert row["first_active_on"] == since
        assert row["substance_id"] == stored.pk
    assert row["biomarker_id"] == Biomarker.objects.get().pk
    assert row["source_id"] == source().pk
    assert row["quote"] == (QUOTE if model == RULE else PREPARATION_QUOTE)
    assert row["resolved_by"] == (review.get("resolved_by") or "")
    # the second run
    assert _store(model, **review) is False
    assert list(table.objects.values()) == before


def test_a_second_run_on_a_later_day_keeps_the_first_day(
    stored: Substance, monkeypatch: pytest.MonkeyPatch
) -> None:
    _store()
    monkeypatch.setattr(timezone, "now", lambda: NOON.replace(month=7))
    assert _store() is False
    assert SafetyRule.objects.get().active_since == DAY


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ({}, {"interval": None}),
        ({"area": "eu"}, {"area": "eu", "interval": None}),
        ({}, {"review_text": "ANOTHER REVIEW"}),
        ({}, CONTESTED),
        (CONTESTED, {}),
        (CONTESTED, KEPT),
        (KEPT, DROPPED),
        ({"substance": None}, {"substance": None, "interval": None}),
    ],
)
def test_a_different_row_for_a_stored_identity_is_refused(
    stored: Substance, first: dict[str, Any], second: dict[str, Any]
) -> None:
    _store(**first)
    before = list(SafetyRule.objects.values())
    assert "new versions are not supported yet" in _refusal(**second)
    assert list(SafetyRule.objects.values()) == before


def test_a_different_preparation_for_a_stored_identity_is_refused(
    stored: Substance,
) -> None:
    _store(PREPARATION)
    assert "a different row" in _refusal(PREPARATION, text="INVENTED")
    assert _store(PREPARATION, **WASHOUT) is True


def test_another_source_makes_a_different_row(stored: Substance) -> None:
    _store()
    other = Source.objects.create(
        name="OTHER", licence="test only", url="https://example.org/o", retrieved_at=DAY
    )
    with pytest.raises(SeedError, match="a different row"):
        store_row(_parsed(RULE), other, "invented.json row 1")


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (FROM_41, TO_52),
        (FROM_41, {"sex": "F"}),
        ({**FROM_41, "sex": "F"}, {**TO_52, "sex": "F"}),
        ({**FROM_41, "substance": None}, {**TO_52, "substance": None}),
        ({**FROM_41, **KEPT}, TO_52),
        ({**FROM_41, "area": "eu"}, {**TO_52, "area": "eu"}),
    ],
)
def test_two_equally_specific_rules_for_one_person_are_refused(
    stored: Substance, first: dict[str, Any], second: dict[str, Any]
) -> None:
    _store(**first)
    assert "equally specific" in _refusal(**second)
    assert SafetyRule.objects.count() == 1


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ({}, FROM_41),  # one is more specific
        (FROM_41, {**TO_52, "sex": "F"}),
        ({"sex": "M"}, {"sex": "F"}),
        ({**FROM_41, "sex": "M"}, {**TO_52, "sex": "F"}),
        (
            {"age_from": "52", "age_from_included": True},
            TO_52,  # 52 is in the first band only
        ),
        ({**FROM_41, "substance": None}, TO_52),
        (FROM_41, {**TO_52, **CONTESTED}),  # one is not in use
        ({**FROM_41, **DROPPED}, TO_52),
        (FROM_41, {**TO_52, "area": "eu"}),  # each area has its own interval
        ({}, {"area": "eu", "interval": None}),
        ({"substance": None}, {"substance": None, "area": "cn"}),
    ],
)
def test_rules_that_never_tie_are_stored_side_by_side(
    stored: Substance, first: dict[str, Any], second: dict[str, Any]
) -> None:
    assert _store(**first) is True
    assert _store(**second) is True


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"state": "withdrawn"}, "no live catalog entry 'substance-a'"),
        ({"slug": "other"}, "no live catalog entry 'substance-a'"),
        ({"substance": None}, "'substance-a' is not linked"),
    ],
)
def test_a_substance_needs_a_live_linked_entry(
    stored: Substance, change: dict[str, Any], said: str
) -> None:
    Entry.objects.update(**change)
    message = _refusal()
    assert "fields.substance" in message
    assert said in message


def test_an_entry_of_another_catalog_does_not_count(stored: Substance) -> None:
    CatalogSource.objects.update(key="other")
    assert "no live catalog entry" in _refusal()


def test_a_refused_row_leaves_nothing_of_its_file(stored: Substance) -> None:
    """The caller's transaction holds the sources and the rows of the whole file."""
    sources, substances = Source.objects.count(), Substance.objects.count()
    with pytest.raises(SeedError, match="fields.biomarker"), transaction.atomic():
        new = Source.objects.create(
            name="NEW",
            licence="test only",
            url="https://example.org/n",
            retrieved_at=DAY,
        )
        store_row(_parsed(RULE), new, "invented.json row 0")
        store_row(_parsed(RULE, biomarker="0000-Z"), new, "invented.json row 1")
    assert not SafetyRule.objects.exists()
    assert Source.objects.count() == sources
    assert Substance.objects.count() == substances
    assert Biomarker.objects.count() == 1


# --- the plan --------------------------------------------------------------------------- #


def _plan(owner: User) -> dict[str, Any]:
    client = APIClient()
    client.force_authenticate(owner)
    response = client.get("/api/planner/plan/")
    assert response.status_code == 200, response.content
    body: dict[str, Any] = response.json()
    return body


def test_a_stored_rule_and_its_preparation_reach_the_plan(stored: Substance) -> None:
    owner = person()
    protocol(owner, take(stored))
    _store()
    _store(PREPARATION)
    body = _plan(owner)
    [item] = body["items"]
    [reason] = item["reasons"]
    assert (reason["interval_days"], reason["gives_interval"]) == (150, True)
    assert reason["rule"]["quote"] == QUOTE
    assert reason["rule"]["source"]["name"] == "INVENTED SOURCE"
    assert reason["start"] == DAY.isoformat()
    [needed] = item["requirements"]
    assert needed["text"] == "come between 7:00 and 09:30"
    assert [gap["code"] for gap in body["gaps"]] == ["no_safety_core"]


# scenario: measurement-planning::rules-of-two-areas-stand-side-by-side
def test_the_rules_of_two_areas_are_stored_and_both_reach_the_plan(
    stored: Substance,
) -> None:
    owner = person()
    protocol(owner, take(stored))
    assert _store() is True
    assert _store(area="eu", interval=START) is True
    assert SafetyRule.objects.in_use().count() == 2
    [item] = _plan(owner)["items"]
    given = {r["rule"]["area"]: r["interval_days"] for r in item["reasons"]}
    assert given == {"us": 150, "eu": 14}


# scenario: measurement-planning::a-contested-rule-is-not-used
def test_a_contested_rule_is_only_a_gap_of_the_plan(stored: Substance) -> None:
    owner = person()
    protocol(owner, take(stored))
    _store(**CONTESTED)
    body = _plan(owner)
    assert body["items"] == []
    [gap] = [gap for gap in body["gaps"] if gap["code"] == "rule_contested"]
    assert gap["review_text"] == "INVENTED DOUBT"
    assert "every 2 weeks" not in json.dumps(body)

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The plan route (M05 b5 part 1). Every name, code, interval and source is invented; the
server's day is DAY. The shape of the answers is tested in test_contract_m05.py."""

import json
import socket
from datetime import UTC, date, datetime
from typing import Any

import pytest
from django.conf import settings
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from planning.models import PlannerSetting, PreparationRequirement, SafetyRule
from protocols.models import Protocol
from tests.contracts import assert_matches_contract, check, load_contract
from tests.reviewed import CONTESTED
from tests.test_committed_demo_dataset import DATASET
from tests.test_planning_inputs import (
    DAY,
    NOON,
    add_version,
    from_getbased,
    marker,
    measure,
    on,
    person,
    preparation,
    protocol,
    result,
    rule,
    substance,
    take,
    waiting_rule,
)

URL = "/api/planner/plan/"
ROW_IDS = ("id", "protocol_id", "report")

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _one_day(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(timezone, "now", lambda: NOON)


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _plan(user: User, **params: str) -> dict[str, Any]:
    response = _client(user).get(URL, params)
    assert response.status_code == 200, response.content
    body: dict[str, Any] = response.json()
    return body


def _codes(body: dict[str, Any]) -> list[str]:
    return [gap["code"] for gap in body["gaps"]]


def _text(body: dict[str, Any]) -> str:
    """The answer without the ids of its rows. PostgreSQL goes on counting them from one
    test to the next, so an id can hold the digits that a test looks for."""

    def without_ids(row: dict[str, Any]) -> dict[str, Any]:
        return {key: row[key] for key in row if key not in ROW_IDS}

    return json.dumps(json.loads(json.dumps(body), object_hook=without_ids))


# --- what the plan says ----------------------------------------------------------------- #


# scenario: measurement-planning::no-rule-is-seeded-and-the-plan-says-so
def test_without_any_stored_rule_the_plan_says_that_it_checked_none():
    assert not SafetyRule.objects.exists()
    assert not PreparationRequirement.objects.exists()
    owner = person()
    protocol(owner, take(substance()))
    body = _plan(owner)
    assert _codes(body) == ["no_safety_rules"]
    assert body["items"] == []


def test_a_line_shows_its_reason_its_interval_and_its_source():
    owner, sub_a, mark = person(), substance(), marker()
    row = protocol(owner, take(sub_a), title="Protocol P")
    stored = rule(sub_a, mark, interval_days=100)
    preparation(mark)
    last = result(owner, mark, -130)

    [item] = _plan(owner)["items"]

    assert item["analyte"] == {"loinc_code": "0000-A", "name": "Marker A"}
    assert (item["types"], item["status"]) == (["safety"], "overdue")
    assert (item["due_on"], item["days_overdue"]) == ("2026-01-31", 30)
    assert item["last_result"] == {
        "date": on(-130).isoformat(),
        "validation_state": "user_confirmed",
        "flag": None,
        "report": last.report_id,
    }
    [reason] = item["reasons"]
    assert reason["protocol"] == {"id": row.pk, "title": "Protocol P"}
    assert reason["intervention"]["name"] == "Substance A"
    assert (reason["interval_days"], reason["gives_interval"]) == (100, True)
    assert (reason["start"], reason["days_active"]) == (on(-200).isoformat(), 201)
    cited = reason["rule"]
    assert (cited["id"], cited["reason"]) == (stored.pk, "INVENTED REASON")
    assert cited["quote"] == "INVENTED QUOTATION, test only"
    assert cited["source"] == {
        "name": "INVENTED SOURCE",
        "version": None,
        "licence": "test only",
        "url": "https://example.org/invented",
        "retrieved_on": "2026-01-01",
    }
    assert cited["review"] == {
        "tool": "TEST TOOL B",
        "reviewed_on": "2026-01-02",
        "verdict": "confirmed",
        "text": "INVENTED REVIEW, test only",
        "resolved_by": None,
        "resolved_on": None,
    }
    [needed] = item["requirements"]
    assert (needed["kind"], needed["text"]) == ("fasting", "INVENTED PREPARATION")


# scenario: measurement-planning::an-overdue-test-projects-no-past-date
def test_an_overdue_test_has_its_first_projected_date_after_the_stated_day():
    owner = person()
    protocol(owner, measure("A", "safety", interval_days=90), offset=-400)
    result(owner, marker(), -300)
    [item] = _plan(owner)["items"]
    assert (item["status"], item["days_overdue"]) == ("overdue", 210)
    assert item["projected_dates"] == [
        {"date": on(days).isoformat(), "type": "safety", "reason": "declared_safety"}
        for days in (90, 180, 270, 360)
    ]
    assert all(later["date"] > "2026-03-02" for later in item["projected_dates"])


def test_a_paused_test_is_listed_without_projected_dates():
    owner, items = person(), (measure("A", "safety", interval_days=90),)
    marker()
    add_version(protocol(owner, *items), -10, "paused", *items)
    [item] = _plan(owner)["items"]
    assert (item["status"], item["projected_dates"]) == ("paused", [])


def test_the_types_of_a_test_are_each_given_once_in_a_fixed_order():
    owner = person()
    marker()
    protocol(
        owner,
        measure("A", "safety", interval_days=30, optional=True),
        measure("A", "baseline"),
        measure("A", "efficacy", interval_days=30),
        measure("A", "safety", interval_days=30),
    )
    protocol(owner, measure("A", "efficacy", interval_days=50))
    [item] = _plan(owner)["items"]
    assert item["types"] == ["safety", "efficacy", "baseline", "optional"]
    optional = [r["type"] for r in item["reasons"] if r["optional"]]
    assert optional == ["optional"]


def test_the_chosen_window_decides_what_is_coming_up():
    owner = person()
    protocol(owner, measure("A", "efficacy", interval_days=30))
    result(owner, marker(), -20)
    assert _plan(owner)["items"][0]["status"] == "planned"
    PlannerSetting.objects.create(owner=owner, window_days=10)
    assert _plan(owner)["items"][0]["status"] == "coming_up"


def test_a_contested_rule_shows_neither_its_interval_nor_its_quotation():
    owner, sub_a = person(), substance()
    protocol(owner, take(sub_a))
    hidden = {"quote": "HIDDEN QUOTATION", "reason": "HIDDEN REASON"}
    waiting_rule(
        sub_a, marker(), interval_days=7351, interval_days_start=7350, **hidden
    )

    body = _plan(owner)

    assert body["items"] == []
    [gap] = [gap for gap in body["gaps"] if gap["code"] == "rule_contested"]
    assert gap["review_text"] == CONTESTED["review_text"]
    assert gap["analyte"]["loinc_code"] == "0000-A"
    assert gap["substance"]["name"] == "Substance A"
    text = _text(body)
    assert not [word for word in ("7351", "7350", "HIDDEN") if word in text]


# scenario: measurement-planning::rules-of-two-areas-stand-side-by-side
def test_two_areas_are_both_in_the_answer_and_nothing_is_averaged():
    owner, sub_a, mark = person(), substance(), marker()
    protocol(owner, take(sub_a))
    rule(sub_a, mark, interval_days=101, quote="INVENTED US WORDS")
    rule(sub_a, mark, interval_days=7, area="eu", quote="INVENTED EU WORDS")
    rule(sub_a, mark, area="cn", quote="INVENTED CN WORDS")
    result(owner, mark, -20)

    body = _plan(owner)

    [item] = body["items"]
    seen = [
        (r["rule"]["area"], r["interval_days"], r["gives_interval"], r["due_on"])
        for r in item["reasons"]
    ]
    # By status and date, as for several substances: the earliest date comes first.
    assert seen == [
        ("eu", 7, True, on(-13).isoformat()),
        ("us", 101, True, on(81).isoformat()),
        ("cn", None, False, None),
    ]
    assert item["due_on"] == on(-13).isoformat()
    assert [r["rule"]["quote"] for r in item["reasons"]] == [
        f"INVENTED {area} WORDS" for area in ("EU", "US", "CN")
    ]
    assert all(r["rule"]["source"]["name"] for r in item["reasons"])
    assert ": 54," not in _text(body)  # the average of 7 and 101
    assert _codes(body) == ["no_safety_core"]


def test_a_contested_rule_names_its_area_beside_the_rule_in_use():
    owner, sub_a, mark = person(), substance(), marker()
    protocol(owner, take(sub_a))
    rule(sub_a, mark, interval_days=100)
    waiting_rule(sub_a, mark, area="eu", interval_days=7351)
    body = _plan(owner)
    [item] = body["items"]
    assert [r["rule"]["area"] for r in item["reasons"]] == ["us"]
    areas = {gap["code"]: gap["area"] for gap in body["gaps"]}
    assert areas == {"no_safety_core": None, "rule_contested": "eu"}
    assert "7351" not in _text(body)


def test_the_gaps_of_the_results_come_after_those_of_the_panel():
    owner, mark = person(), marker()
    protocol(owner, {"name": "Something"}, measure("A", "efficacy", interval_days=30))
    result(owner, mark, None)
    read_by_ai = result(owner, mark, None, validation_state="entered")
    from_getbased(read_by_ai, "ai_read", -5)
    body = _plan(owner)
    assert _codes(body) == [
        "no_safety_rules",
        "not_linked",
        "undated_result",
        "unconfirmed_result",
    ]
    assert body["gaps"][-1]["result"] == {
        "date": on(-5).isoformat(),
        "validation_state": "entered",
        "flag": "ai_read",
        "report": read_by_ai.report_id,
    }


# --- the same plan, and no model -------------------------------------------------------- #


def _full(owner: User) -> None:
    sub_a = substance()
    protocol(owner, take(sub_a, phase=None), measure("B", "efficacy", interval_days=9))
    rule(sub_a, marker(), interval_days=100, interval_days_start=20)
    rule(None, marker("B"), interval_days=50)
    preparation(marker("B"))
    result(owner, marker("B"), -30)


# scenario: measurement-planning::same-inputs-same-plan
def test_two_calls_for_one_day_give_the_same_body_and_name_the_day():
    owner = person()
    _full(owner)
    first, second = (_client(owner).get(URL, {"as_of": "2026-03-02"}) for _ in range(2))
    assert first.status_code == 200
    assert first.content == second.content
    assert first.json()["as_of"] == "2026-03-02"
    assert len(first.json()["items"]) == 2


# scenario: measurement-planning::no-model-is-called-to-compute-a-plan
def test_a_plan_is_computed_when_every_outgoing_call_fails(
    monkeypatch: pytest.MonkeyPatch,
):
    owner = person()
    _full(owner)
    before = _plan(owner)

    def refuse(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("the plan reached the network")

    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, refuse)
    for name in ("getaddrinfo", "create_connection"):
        monkeypatch.setattr(socket, name, refuse)
    with pytest.raises(AssertionError, match="reached the network"):
        socket.create_connection(("example.org", 443))
    assert _plan(owner) == before
    assert before["items"]


# --- who may read, and which day -------------------------------------------------------- #


def test_a_visitor_is_refused():
    assert APIClient().get(URL).status_code == 401


def test_only_reading_is_possible():
    client = _client(person())
    for method in ("post", "put", "patch", "delete"):
        assert getattr(client, method)(URL).status_code == 405


def test_two_people_never_see_each_other():
    one = person(date_of_birth=date(1981, 7, 23), sex="F")
    two = person("two")
    protocol(one, measure("A", "efficacy", interval_days=30), title="Protocol ONE")
    protocol(two, measure("B", "efficacy", interval_days=30), title="Protocol TWO")
    first, second = result(one, marker("A"), -3), result(two, marker("B"), -4)
    # Results of the other person for the marker in one's own plan.
    result(two, marker("A"), -1)
    result(one, marker("B"), -2)

    bodies = [_plan(one), _plan(two)]

    lines = [[i["analyte"]["loinc_code"] for i in b["items"]] for b in bodies]
    assert lines == [["0000-A"], ["0000-B"]]
    reports = [b["items"][0]["last_result"]["report"] for b in bodies]
    assert reports == [first.report_id, second.report_id]
    texts = [_text(body) for body in bodies]
    assert "TWO" not in texts[0] and "ONE" not in texts[1]
    for text in texts:
        for private in ("@example.com", "1981-07-23", "987"):  # 987.654 is the value
            assert private not in text
        for key in ("user", "user_id", "owner", "owner_id", "email", "value"):
            assert f'"{key}":' not in text


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_the_day_may_be_one_day_from_the_server(offset: int):
    day = on(offset).isoformat()
    assert _plan(person(), as_of=day)["as_of"] == day


def test_without_a_day_the_plan_is_for_the_utc_day_of_the_server(
    monkeypatch: pytest.MonkeyPatch,
):
    owner = person()
    assert _plan(owner)["as_of"] == DAY.isoformat()
    last_minute = datetime(2026, 3, 2, 23, 59, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: last_minute)
    assert _plan(owner)["as_of"] == DAY.isoformat()


@pytest.mark.parametrize(
    "raw",
    [
        *("", "nope", "2026-02-30", "20260302", "2026-W10-1", "2026-03-02T00:00"),
        *(" 2026-03-02", "2026-02-28", "2026-03-04", "0001-01-01", "9999-12-31"),
    ],
)
def test_another_day_or_no_date_is_refused(raw: str):
    response = _client(person()).get(URL, {"as_of": raw})
    assert response.status_code == 400
    assert list(response.json()) == ["as_of"]


def test_the_route_is_rate_limited(monkeypatch: pytest.MonkeyPatch):
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["planner"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "planner": "2/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(person())
    assert [client.get(URL).status_code for _ in range(3)] == [200, 200, 429]


# --- the demo personas ------------------------------------------------------------------ #


# scenario: measurement-planning::no-rule-is-seeded-and-the-plan-says-so
def test_each_demo_persona_has_a_plan_that_says_no_rule_is_stored(
    settings: Any, monkeypatch: pytest.MonkeyPatch
):
    """The tests they declare are checked in test_demo_declared_tests.py."""
    # A label of the file was read on this day, so DAY would be before it.
    load_day = datetime(2026, 12, 31, 12, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: load_day)
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    call_command("load_demo", personas=str(DATASET), verbosity=0)
    contract = load_contract(check.DEFAULT_ROOT / "m05" / "api.json")
    personas = User.objects.filter(is_demo=True)
    assert personas.count() == 3
    for persona in personas:
        assert Protocol.objects.filter(owner=persona).exists()
        body = _plan(persona)
        assert_matches_contract(contract, "GET", URL, 200, body)
        assert "no_safety_rules" in _codes(body)

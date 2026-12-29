# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M04 contract, nutrition and exercise routes (x05 d03 part 5).

The seven routes of backend/protocols/urls.py:18-30 (nutrition plan, adherence list,
adherence day, TDEE; exercise profile, session list, one session) are called through the
Django test client for every status the contract lists, and the real response is checked
against openspec/contracts/m04/api.json. All rows are hand-written synthetic fixtures
(invented TEST- notes, a made-up pattern of days): no real meal, dose, code or citation.
The route-to-contract comparison is in test_contract_m04.py.
"""

from __future__ import annotations

import copy
import re
from datetime import timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient

from accounts.models import User
from protocols.models import (
    EatingPattern,
    ExerciseKind,
    IntakeState,
    NutritionAdherenceState,
)
from tests.contracts import assert_matches_contract, check
from tests.test_contract_m03_protocols import session_client
from tests.test_contract_m04 import (
    CONTRACT,
    DAY,
    EXERCISE,
    NOW,
    PREFIX,
    TODAY,
    drift_lines,
    signed_in,
    throttle,
)

PLAN = PREFIX + "nutrition/plan/"
ADHERENCE = PREFIX + "nutrition/adherence/"
ADHERENCE_DAY = PREFIX + "nutrition/adherence/{day}/"
TDEE = PREFIX + "nutrition/tdee/"
PROFILE = PREFIX + "exercise/profile/"
SESSIONS = PREFIX + "exercise/sessions/"
SESSION = PREFIX + "exercise/sessions/{day}/{kind}/{occurrence}/"
ROUTES = (PLAN, ADHERENCE, ADHERENCE_DAY, TDEE, PROFILE, SESSIONS, SESSION)
PLAN_BODY = {
    "pattern": "intermittent_fasting",
    "window_start": "12:00",
    "window_end": "20:00",
    "carbohydrate_percent": "40",
    "protein_percent": "30",
    "fat_percent": "30",
}
MONDAY = DAY.isoformat()
TUESDAY = (DAY + timedelta(days=1)).isoformat()
WEEK = {"from": MONDAY, "to": (DAY + timedelta(days=13)).isoformat()}
LATE = (NOW - timedelta(days=400)).isoformat()
AHEAD = (NOW + timedelta(days=5)).isoformat()

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _frozen_today(monkeypatch):
    monkeypatch.setattr(timezone, "localdate", lambda: NOW)


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def owner_user() -> User:
    made: User = User.objects.create_user(email="owner@example.com", password=None)
    return made


@pytest.fixture
def owner(owner_user: User) -> APIClient:
    return signed_in(owner_user)


@pytest.fixture
def other() -> APIClient:
    return signed_in(User.objects.create_user(email="other@example.com", password=None))


def at(template: str, day: str = MONDAY, kind: str = "strength", occurrence: int = 1):
    return template.format(day=day, kind=kind, occurrence=occurrence)


def call(client: APIClient, method: str, target: str, data: Any = None) -> Response:
    verb = getattr(client, method.lower())
    answer: Response = (
        verb(target, data) if method == "GET" else verb(target, data, format="json")
    )
    return answer


def answered(method: str, target: str, response: Response, status: int) -> Any:
    """Assert the status and the contract; return the decoded body (None for 204)."""
    assert response.status_code == status, response.content
    if status == 204:
        assert response.content == b""
        body = None
    else:
        body = response.json()
    assert_matches_contract(CONTRACT, method, target.split("?")[0], status, body)
    return body


def ask(client: APIClient, method: str, target: str, status: int, data: Any = None):
    return answered(method, target, call(client, method, target, data), status)


def refused(client: APIClient, method: str, target: str, key: str, data: Any = None):
    """A 400 that follows the contract and holds one message under `key`."""
    body = ask(client, method, target, 400, data)
    assert set(body) == {key}, body
    assert isinstance(body[key], str) and body[key]


def declare_plan(client: APIClient) -> dict[str, Any]:
    made: dict[str, Any] = ask(client, "PUT", PLAN, 200, PLAN_BODY)
    return made


def declare_exercise(client: APIClient, body: dict[str, Any] | None = None):
    made: dict[str, Any] = ask(client, "PUT", PROFILE, 200, body or EXERCISE)
    return made


# --- nutrition plan -----------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_nutrition_plan_follows_the_contract(owner, other):
    assert ask(owner, "GET", PLAN, 404) == {"detail": "Not found."}
    made = declare_plan(owner)
    assert made["pattern"] == "intermittent_fasting"
    assert (made["window_start"], made["window_end"]) == ("12:00", "20:00")
    shares = [
        made[k] for k in ("carbohydrate_percent", "protein_percent", "fat_percent")
    ]
    assert sum(float(share) for share in shares) == 100
    assert ask(owner, "GET", PLAN, 200) == made
    bare = ask(owner, "PUT", PLAN, 200, {"pattern": "omad"})
    assert [bare[k] for k in ("window_start", "carbohydrate_percent")] == [None, None]
    assert ask(owner, "GET", PLAN, 200) == bare
    assert ask(other, "GET", PLAN, 404) == {"detail": "Not found."}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_nutrition_plan_refusals_follow_the_contract(owner):
    for body in (
        [],
        {"pattern": "TEST-unknown"},
        {"pattern": "omad", "calories": 1},
        {"pattern": "omad", "window_start": "12:00"},
        {"pattern": "omad", "window_start": "12:00", "window_end": "12:00"},
        {**PLAN_BODY, "fat_percent": "20"},
        {**PLAN_BODY, "protein_percent": None},
    ):
        refused(owner, "PUT", PLAN, "detail", body)
    ask(owner, "GET", PLAN, 404)


# --- nutrition adherence ------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_nutrition_adherence_list_follows_the_contract(owner, other):
    query = {"from": MONDAY, "to": TUESDAY}
    empty = ask(owner, "GET", ADHERENCE, 200, query)
    assert [d["state"] for d in empty["days"]] == [None, None]
    declare_plan(owner)
    day = at(ADHERENCE_DAY)
    ask(owner, "PUT", day, 200, {"state": "deviated", "note": "TEST note"})
    days = ask(owner, "GET", ADHERENCE, 200, query)["days"]
    assert [(d["date"], d["state"], d["note"]) for d in days] == [
        (MONDAY, "deviated", "TEST note"),
        (TUESDAY, None, ""),
    ]
    assert days[1]["state_set_at"] is None and days[0]["state_set_at"]
    assert [d["state"] for d in ask(other, "GET", ADHERENCE, 200, query)["days"]] == [
        None,
        None,
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_nutrition_adherence_list_refusals_follow_the_contract(owner):
    refused(owner, "GET", ADHERENCE, "from")
    refused(owner, "GET", ADHERENCE, "to", {"from": MONDAY})
    refused(owner, "GET", ADHERENCE, "from", {"from": "x", "to": MONDAY})
    refused(owner, "GET", ADHERENCE, "detail", {"from": TUESDAY, "to": MONDAY})
    long = {"from": MONDAY, "to": (DAY + timedelta(days=40)).isoformat()}
    refused(owner, "GET", ADHERENCE, "detail", long)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_nutrition_adherence_day_follows_the_contract(owner, other):
    declare_plan(owner)
    target = at(ADHERENCE_DAY)
    ask(owner, "GET", target, 404)
    followed = ask(owner, "PUT", target, 200, {"state": "followed"})
    assert (followed["date"], followed["state"], followed["note"]) == (
        MONDAY,
        "followed",
        "",
    )
    assert ask(owner, "GET", target, 200) == followed
    deviated = ask(owner, "PUT", target, 200, {"state": "deviated", "note": "TEST"})
    assert (deviated["state"], deviated["note"]) == ("deviated", "TEST")
    assert ask(owner, "GET", target, 200) == deviated
    ask(other, "GET", target, 404)
    ask(other, "DELETE", target, 404)
    assert ask(owner, "DELETE", target, 204) is None
    ask(owner, "GET", target, 404)
    ask(owner, "DELETE", target, 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_nutrition_adherence_day_refusals_follow_the_contract(owner):
    target = at(ADHERENCE_DAY)
    refused(owner, "PUT", target, "detail", {"state": "followed"})  # no plan yet
    declare_plan(owner)
    for body in (
        [],
        {},
        {"state": "done"},
        {"state": "followed", "note": "TEST"},
        {"state": "deviated", "note": 5},
        {"state": "deviated", "note": "x" * 501},
    ):
        refused(owner, "PUT", target, "detail", body)
    refused(owner, "PUT", at(ADHERENCE_DAY, AHEAD), "detail", {"state": "followed"})
    refused(owner, "PUT", at(ADHERENCE_DAY, LATE), "detail", {"state": "followed"})
    for method in ("GET", "PUT", "DELETE"):
        refused(owner, method, at(ADHERENCE_DAY, "not-a-date"), "date", {"state": "x"})


# --- TDEE ---------------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_tdee_follows_the_contract(owner, other):
    bare = ask(owner, "GET", TDEE, 200)
    assert (bare["value"], bare["unit"], bare["formula"]) == (None, None, None)
    assert bare["activity_level"] is None
    assert [m["code"] for m in bare["missing"]] == [
        "formula_source",
        "biological_profile",
        "activity_level",
    ]
    assert bare["missing"][1]["fields"] == [
        "date_of_birth",
        "sex",
        "ethnicity",
        "height_cm",
    ]
    declare_exercise(owner)
    declared = ask(owner, "GET", TDEE, 200)
    assert declared["activity_level"] == {
        "strength": "yes",
        "cardio": "no",
        "mobility": "no",
        "hiit": "no",
    }
    assert [m["code"] for m in declared["missing"]] == [
        "formula_source",
        "biological_profile",
    ]
    assert ask(other, "GET", TDEE, 200)["activity_level"] is None


# --- exercise profile ---------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_profile_follows_the_contract(owner, other):
    ask(owner, "GET", PROFILE, 404)
    made = declare_exercise(owner)
    assert made["strength"] is True and made["cardio"] is False
    assert made["strength_cadence"]["mode"] == "days_of_week"
    assert made["cardio_cadence"] is None and made["start_date"] == MONDAY
    assert ask(owner, "GET", PROFILE, 200) == made
    off = {k: False for k in ("strength", "cardio", "mobility", "hiit")}
    bare = ask(owner, "PUT", PROFILE, 200, off)
    assert bare["start_date"] is None and bare["strength_cadence"] is None
    assert ask(owner, "GET", PROFILE, 200) == bare
    ask(other, "GET", PROFILE, 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_profile_refusals_follow_the_contract(owner):
    off = {"strength": False, "cardio": False, "mobility": False, "hiit": False}
    cadence = {"mode": "daily", "times_per_day": 1}
    for body in (
        [],
        {},
        {**off, "sets": 3},
        {**off, "strength": "yes"},
        {**off, "cardio_cadence": cadence, "start_date": MONDAY},
        {**off, "strength": True, "strength_cadence": cadence},
        {**off, "start_date": MONDAY},
        {**off, "strength": True, "strength_cadence": {"mode": "TEST"}},
    ):
        refused(owner, "PUT", PROFILE, "detail", body)
    ask(owner, "GET", PROFILE, 404)


# --- exercise sessions --------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_session_list_follows_the_contract(owner, other):
    assert ask(owner, "GET", SESSIONS, 200, WEEK)["sessions"] == []
    declare_exercise(owner)
    sessions = ask(owner, "GET", SESSIONS, 200, WEEK)["sessions"]
    assert [(s["date"], s["kind"], s["occurrence_index"]) for s in sessions] == [
        (MONDAY, "strength", 1),
        ((DAY + timedelta(days=7)).isoformat(), "strength", 1),
    ]
    assert {s["state"] for s in sessions} == {None}
    one = ask(owner, "GET", SESSIONS, 200, {"date": MONDAY})
    assert (one["from"], one["to"]) == (MONDAY, MONDAY) and len(one["sessions"]) == 1
    ask(owner, "PUT", at(SESSION), 200, {"state": "done"})
    assert ask(owner, "GET", SESSIONS, 200, WEEK)["sessions"][0]["state"] == "done"
    assert ask(other, "GET", SESSIONS, 200, WEEK)["sessions"] == []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_session_list_refusals_follow_the_contract(owner):
    refused(owner, "GET", SESSIONS, "detail")
    refused(owner, "GET", SESSIONS, "detail", {"date": MONDAY, "from": MONDAY})
    refused(owner, "GET", SESSIONS, "date", {"date": "x"})
    refused(owner, "GET", SESSIONS, "from", {"from": "x", "to": MONDAY})
    refused(owner, "GET", SESSIONS, "detail", {"from": TUESDAY, "to": MONDAY})
    long = {"from": MONDAY, "to": (DAY + timedelta(days=40)).isoformat()}
    refused(owner, "GET", SESSIONS, "detail", long)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_session_follows_the_contract(owner, other):
    target = at(SESSION)
    ask(owner, "GET", target, 404)  # no profile, so nothing is due
    declare_exercise(owner)
    planned = ask(owner, "GET", target, 200)
    assert planned == {
        "date": MONDAY,
        "kind": "strength",
        "occurrence_index": 1,
        "state": None,
        "note": "",
        "state_set_at": None,
    }
    marked = ask(owner, "PUT", target, 200, {"state": "partial", "note": "TEST"})
    assert (marked["state"], marked["note"]) == ("partial", "TEST")
    assert marked["state_set_at"] is not None
    assert ask(owner, "GET", target, 200) == marked
    ask(other, "GET", target, 404)
    ask(other, "PUT", target, 404, {"state": "done"})
    ask(other, "DELETE", target, 404)
    assert ask(owner, "DELETE", target, 204) is None
    assert ask(owner, "GET", target, 200) == planned
    ask(owner, "DELETE", target, 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_session_that_is_not_due_is_404(owner):
    declare_exercise(owner)
    not_due = at(SESSION, TUESDAY)
    ask(owner, "GET", not_due, 404)
    ask(owner, "PUT", not_due, 404, {"state": "done"})
    ask(owner, "GET", at(SESSION, kind="cardio"), 404)
    ask(owner, "GET", at(SESSION, kind="hiit"), 404)
    ask(owner, "GET", at(SESSION, occurrence=2), 404)
    ask(owner, "GET", at(SESSION, occurrence=25), 404)
    ask(owner, "DELETE", at(SESSION, kind="hiit"), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_exercise_session_refusals_follow_the_contract(owner):
    declare_exercise(owner)
    target = at(SESSION)
    for body in (
        [],
        {},
        {"state": "followed"},
        {"state": "done", "load": 5},
        {"state": "done", "note": 5},
        {"state": "done", "note": "x" * 501},
    ):
        refused(owner, "PUT", target, "detail", body)
    refused(owner, "PUT", at(SESSION, AHEAD), "detail", {"state": "done"})
    refused(owner, "PUT", at(SESSION, LATE), "detail", {"state": "done"})
    for method in ("GET", "PUT", "DELETE"):
        refused(owner, method, at(SESSION, "not-a-date"), "date", {"state": "done"})


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_the_mark_url_of_a_today_exercise_item_is_a_route_of_the_contract(owner):
    """Q1824: the Today list gives the route that marks an exercise session."""
    declare_exercise(owner)
    items = ask(owner, "GET", TODAY, 200, {"date": MONDAY})["items"]
    mark = items[0]["mark_url"]
    assert items[0]["kind"] == "exercise_session"
    assert mark == at(SESSION)
    assert (
        re.sub(r"/[^/]+/[^/]+/[^/]+/$", "/{day}/{kind}/{occurrence}/", mark) == SESSION
    )
    assert SESSION in CONTRACT["paths"]
    assert ask(owner, "PUT", mark, 200, {"state": "skipped"})["state"] == "skipped"
    after = ask(owner, "GET", TODAY, 200, {"date": MONDAY})["items"]
    assert after[0]["state"] == "skipped"


# --- the enums ----------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_enums_are_the_choices_of_the_models():
    schemas = CONTRACT["components"]["schemas"]
    patterns = [*EatingPattern.values]
    assert schemas["NutritionPlan"]["properties"]["pattern"]["enum"] == patterns
    assert schemas["NutritionPlanRequest"]["properties"]["pattern"]["enum"] == patterns
    followed = [*NutritionAdherenceState.values]
    assert schemas["NutritionDay"]["properties"]["state"]["enum"] == [*followed, None]
    assert schemas["NutritionDayRequest"]["properties"]["state"]["enum"] == followed
    states = [*IntakeState.values]
    assert schemas["ExerciseSession"]["properties"]["state"]["enum"] == [*states, None]
    assert schemas["ExerciseSessionRequest"]["properties"]["state"]["enum"] == states
    assert schemas["ExerciseSession"]["properties"]["kind"]["enum"] == [
        *ExerciseKind.values
    ]


# --- 401, 403 and 429 ---------------------------------------------------------------

OPERATIONS = [
    ("GET", PLAN, None),
    ("PUT", PLAN, PLAN_BODY),
    ("GET", ADHERENCE, WEEK),
    ("GET", ADHERENCE_DAY, None),
    ("PUT", ADHERENCE_DAY, {"state": "followed"}),
    ("DELETE", ADHERENCE_DAY, None),
    ("GET", TDEE, None),
    ("GET", PROFILE, None),
    ("PUT", PROFILE, EXERCISE),
    ("GET", SESSIONS, WEEK),
    ("GET", SESSION, None),
    ("PUT", SESSION, {"state": "done"}),
    ("DELETE", SESSION, None),
]
SCOPES = {
    PLAN: "nutrition",
    ADHERENCE: "nutrition",
    ADHERENCE_DAY: "nutrition",
    TDEE: "nutrition",
    PROFILE: "exercise",
    SESSIONS: "exercise",
    SESSION: "exercise",
}
WRITES = [case for case in OPERATIONS if case[0] != "GET"]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template", "body"), OPERATIONS)
def test_anonymous_requests_are_401(method, template, body):
    target = at(template)
    body401 = ask(APIClient(), method, target, 401, body)
    assert set(body401) == {"detail"}
    bad = APIClient()
    bad.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    assert {"detail", "code", "messages"} <= set(ask(bad, method, target, 401, body))


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template", "body"), WRITES)
def test_a_browser_session_without_a_csrf_token_is_403(
    method, template, body, owner_user
):
    browser = session_client(owner_user)
    target = at(template)
    assert ask(browser, method, target, 403, body)["detail"].startswith("CSRF")
    ask(browser, "GET", PLAN, 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template", "body"), OPERATIONS)
def test_every_route_is_rate_limited_per_user(
    method, template, body, owner, other, monkeypatch
):
    throttle(monkeypatch, SCOPES[template])
    target = at(template)
    call(owner, method, target, body)
    limited = call(owner, method, target, body)
    assert set(answered(method, target, limited, 429)) == {"detail"}
    assert limited["Retry-After"].isdigit()
    assert call(other, method, target, body).status_code != 429


# --- the statuses -------------------------------------------------------------------

CALLED = {
    ("GET", PLAN, 200),
    ("GET", PLAN, 401),
    ("GET", PLAN, 404),
    ("GET", PLAN, 429),
    ("PUT", PLAN, 200),
    ("PUT", PLAN, 400),
    ("PUT", PLAN, 401),
    ("PUT", PLAN, 403),
    ("PUT", PLAN, 429),
    ("GET", ADHERENCE, 200),
    ("GET", ADHERENCE, 400),
    ("GET", ADHERENCE, 401),
    ("GET", ADHERENCE, 429),
    ("GET", ADHERENCE_DAY, 200),
    ("GET", ADHERENCE_DAY, 400),
    ("GET", ADHERENCE_DAY, 401),
    ("GET", ADHERENCE_DAY, 404),
    ("GET", ADHERENCE_DAY, 429),
    ("PUT", ADHERENCE_DAY, 200),
    ("PUT", ADHERENCE_DAY, 400),
    ("PUT", ADHERENCE_DAY, 401),
    ("PUT", ADHERENCE_DAY, 403),
    ("PUT", ADHERENCE_DAY, 429),
    ("DELETE", ADHERENCE_DAY, 204),
    ("DELETE", ADHERENCE_DAY, 400),
    ("DELETE", ADHERENCE_DAY, 401),
    ("DELETE", ADHERENCE_DAY, 403),
    ("DELETE", ADHERENCE_DAY, 404),
    ("DELETE", ADHERENCE_DAY, 429),
    ("GET", TDEE, 200),
    ("GET", TDEE, 401),
    ("GET", TDEE, 429),
    ("GET", PROFILE, 200),
    ("GET", PROFILE, 401),
    ("GET", PROFILE, 404),
    ("GET", PROFILE, 429),
    ("PUT", PROFILE, 200),
    ("PUT", PROFILE, 400),
    ("PUT", PROFILE, 401),
    ("PUT", PROFILE, 403),
    ("PUT", PROFILE, 429),
    ("GET", SESSIONS, 200),
    ("GET", SESSIONS, 400),
    ("GET", SESSIONS, 401),
    ("GET", SESSIONS, 429),
    ("GET", SESSION, 200),
    ("GET", SESSION, 400),
    ("GET", SESSION, 401),
    ("GET", SESSION, 404),
    ("GET", SESSION, 429),
    ("PUT", SESSION, 200),
    ("PUT", SESSION, 400),
    ("PUT", SESSION, 401),
    ("PUT", SESSION, 403),
    ("PUT", SESSION, 404),
    ("PUT", SESSION, 429),
    ("DELETE", SESSION, 204),
    ("DELETE", SESSION, 400),
    ("DELETE", SESSION, 401),
    ("DELETE", SESSION, 403),
    ("DELETE", SESSION, 404),
    ("DELETE", SESSION, 429),
}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the calls above, and its call are updated."""
    listed = {
        (method.upper(), target, int(status))
        for target in ROUTES
        for method, operation in CONTRACT["paths"][target].items()
        if method in check.METHODS
        for status in operation["responses"]
    }
    assert listed == CALLED


# --- drift is named -----------------------------------------------------------------


def drifted(schema: str, change: Any) -> dict[str, Any]:
    made = copy.deepcopy(CONTRACT)
    change(made["components"]["schemas"][schema])
    return made


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_response_property_names_the_endpoint_and_the_property(owner):
    declare_plan(owner)

    def remove(schema: dict[str, Any]) -> None:
        del schema["properties"]["pattern"]
        schema["required"].remove("pattern")

    assert drift_lines(
        drifted("NutritionPlan", remove), "GET", PLAN, owner.get(PLAN)
    ) == [
        f"GET {PLAN} -> 200: response drifts from the contract:",
        "  $.pattern: property is not in the contract",
    ]
    declare_exercise(owner)
    target = at(SESSION)

    def remove_state(schema: dict[str, Any]) -> None:
        del schema["properties"]["note"]
        schema["required"].remove("note")

    assert drift_lines(
        drifted("ExerciseSession", remove_state), "GET", target, owner.get(target)
    ) == [
        f"GET {target} -> 200: response drifts from the contract:",
        "  $.note: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_added_required_property_names_the_endpoint_and_the_property(owner):
    def add(schema: dict[str, Any]) -> None:
        schema["properties"]["calories"] = {"type": "integer"}
        schema["required"].append("calories")

    assert drift_lines(drifted("Tdee", add), "GET", TDEE, owner.get(TDEE)) == [
        f"GET {TDEE} -> 200: response drifts from the contract:",
        "  $.calories: required property is missing",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_changed_property_type_names_the_endpoint_and_the_property(owner):
    declare_exercise(owner)
    target = at(SESSION)

    def retype(schema: dict[str, Any]) -> None:
        schema["properties"]["occurrence_index"] = {"type": "string"}

    assert drift_lines(
        drifted("ExerciseSession", retype), "GET", target, owner.get(target)
    ) == [
        f"GET {target} -> 200: response drifts from the contract:",
        "  $.occurrence_index: expected string, got integer",
    ]
    listing = ADHERENCE + f"?from={MONDAY}&to={MONDAY}"

    def retype_day(schema: dict[str, Any]) -> None:
        schema["properties"]["date"] = {"type": "integer"}

    response = owner.get(ADHERENCE, {"from": MONDAY, "to": MONDAY})
    assert drift_lines(
        drifted("NutritionDay", retype_day), "GET", listing.split("?")[0], response
    ) == [
        f"GET {ADHERENCE} -> 200: response drifts from the contract:",
        "  $.days[0].date: expected integer, got string",
    ]

    def retype_value(schema: dict[str, Any]) -> None:
        schema["properties"]["value"] = {"type": "string"}

    assert drift_lines(drifted("Tdee", retype_value), "GET", TDEE, owner.get(TDEE)) == [
        f"GET {TDEE} -> 200: response drifts from the contract:",
        "  $.value: expected string, got null",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_undeclared_status_names_the_endpoint_and_the_status(owner):
    gone = copy.deepcopy(CONTRACT)
    del gone["paths"][SESSION]["delete"]["responses"]["404"]
    target = at(SESSION)
    response = owner.delete(target)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            gone, "DELETE", target, response.status_code, response.json()
        )
    assert str(caught.value) == (
        f"DELETE {target} -> 404: status 404 is not in the contract "
        "(documented: 204, 400, 401, 403, 429)"
    )

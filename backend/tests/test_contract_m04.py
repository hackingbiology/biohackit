# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M04 contract (x05 d03 part 4): openspec/contracts/m04/api.json.

The five therapy routes of backend/protocols/urls.py:10-17 and the six routes of
backend/protocols/daily_log_urls.py are called through the Django test client and the
real response is checked against the contract, for each status the contract lists.
PENDING (shared with test_contract_m03_protocols.py) is empty: the seven nutrition and
exercise routes of the same URL file are called by test_contract_m04_nutrition_exercise.py
(part 5 of d03). All rows are hand-written synthetic fixtures (invented names, TEST- labels): no real therapy, dose, code or
citation.
"""

from __future__ import annotations

import copy
import itertools
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.urls import URLPattern, path, resolve
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from core.cadence import MODES
from protocols import daily_log_urls, therapy_views
from protocols import urls as protocol_urls
from protocols.models import IntakeEvent, IntakeState, Protocol
from tests.contracts import assert_matches_contract, check, load_contract
from tests.test_contract_m03_protocols import (
    PENDING,
    _concrete,
    _contract_path,
    route_differences,
    session_client,
)

CONTRACT_PATH = check.DEFAULT_ROOT / "m04" / "api.json"
CONTRACT = load_contract(CONTRACT_PATH)
PREFIX = "/api/protocols/"
DAILY_PREFIX = "/api/daily-log/"
TYPES = PREFIX + "therapy-types/"
THERAPIES = PREFIX + "therapies/"
THERAPY = PREFIX + "therapies/{pk}/"
SESSIONS = PREFIX + "therapies/{pk}/sessions/"
SESSION_STATE = PREFIX + "therapy-sessions/{pk}/state/"
TODAY = DAILY_PREFIX + "today/"
INTAKES = DAILY_PREFIX + "intakes/"
INTAKE_GROUP = DAILY_PREFIX + "intakes/bulk/"
INTAKE_STATE = DAILY_PREFIX + "intakes/{pk}/state/"
INTAKE_MARK = DAILY_PREFIX + "intakes/{protocol}/{version}/{key}/{day}/{occurrence}/"
DAILY_SESSIONS = DAILY_PREFIX + "therapy-sessions/"
DESCRIBED = {
    PREFIX + "nutrition/plan/",
    PREFIX + "nutrition/adherence/",
    PREFIX + "nutrition/adherence/{day}/",
    PREFIX + "nutrition/tdee/",
    PREFIX + "exercise/profile/",
    PREFIX + "exercise/sessions/",
    PREFIX + "exercise/sessions/{day}/{kind}/{occurrence}/",
    TYPES,
    THERAPIES,
    THERAPY,
    SESSIONS,
    SESSION_STATE,
    TODAY,
    INTAKES,
    INTAKE_GROUP,
    INTAKE_STATE,
    INTAKE_MARK,
    DAILY_SESSIONS,
}
UNKNOWN = 999999
DAY = date(2026, 1, 5)  # a Monday
NOW = date(2026, 2, 1)  # frozen "today", so the fixed dates stay inside the window
CHANGED = datetime(2026, 2, 1, 12, tzinfo=UTC)  # NOW, for versions made that day
DAILY = {"mode": "daily", "times_per_day": 1}
EXERCISE = {
    "strength": True,
    "cardio": False,
    "mobility": False,
    "hiit": False,
    "strength_cadence": {"mode": "days_of_week", "days_of_week": [1]},
    "start_date": DAY.isoformat(),
}

NAMES = itertools.count(1)
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _frozen_today(monkeypatch):
    monkeypatch.setattr(timezone, "localdate", lambda: NOW)


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


def signed_in(user: User) -> APIClient:
    api = APIClient()
    api.force_authenticate(user)
    return api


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


def url(template: str, **ids: int | str) -> str:
    return template.format(**ids)


def post(client: APIClient, target: str, body: Any = None) -> Response:
    response: Response = client.post(target, body, format="json")
    return response


def put(client: APIClient, target: str, body: Any = None) -> Response:
    response: Response = client.put(target, body, format="json")
    return response


def matches(method: str, target: str, response: Response, status: int) -> Any:
    """Assert the status and the contract; return the decoded body."""
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, method, target.split("?")[0], status, body)
    return body


def refused(method: str, target: str, response: Response, key: str) -> None:
    """A 400 that follows the contract and holds one message under `key`."""
    body = matches(method, target, response, 400)
    assert set(body) == {key}, body


def a_type(client: APIClient, name: str = "TEST type") -> dict[str, Any]:
    body = {"name": name, "parameters": [{"name": "TEST param", "unit": "TEST-unit"}]}
    made: dict[str, Any] = matches("POST", TYPES, post(client, TYPES, body), 201)
    return made


def a_therapy(client: APIClient, **extra: Any) -> dict[str, Any]:
    body = {
        "therapy_type": a_type(client, f"TEST type {next(NAMES)}")["id"],
        "cadence": DAILY,
        "start_date": DAY.isoformat(),
        "values": [{"parameter": "TEST param", "value": "1.5", "unit": "TEST-unit"}],
        **extra,
    }
    made: dict[str, Any] = matches(
        "POST", THERAPIES, post(client, THERAPIES, body), 201
    )
    return made


def some_sessions(client: APIClient, days: int = 2) -> tuple[int, list[dict[str, Any]]]:
    tid = a_therapy(client)["id"]
    window = {
        "from": DAY.isoformat(),
        "to": (DAY + timedelta(days=days - 1)).isoformat(),
    }
    target = url(SESSIONS, pk=tid)
    return tid, matches("POST", target, post(client, target, window), 200)


def started(client: APIClient, interventions: list[dict[str, Any]]) -> int:
    """A protocol in effect and tracked since DAY."""
    body = {
        "title": "TEST protocol",
        "level": "medical",
        "interventions": interventions,
    }
    pid: int = client.post(PREFIX, body, format="json").json()["id"]
    client.patch(f"{PREFIX}{pid}/", {"state": "active", "reason": "go"}, format="json")
    Protocol.objects.filter(pk=pid).update(in_effect_since=DAY, tracked_since=DAY)
    return pid


def some_intakes(client: APIClient, names: list[str]) -> list[str]:
    """The address of one daily intake on DAY for each name."""
    pid = started(
        client, [{"name": n, "schedule": "morning", "cadence": DAILY} for n in names]
    )
    return [
        url(
            INTAKE_MARK,
            protocol=pid,
            version=1,
            key=key,
            day=DAY.isoformat(),
            occurrence=1,
        )
        for key in range(len(names))
    ]


def some_marks(client: APIClient, names: list[str]) -> list[int]:
    """The ids of stored intakes, all marked as missed."""
    return [
        matches("PUT", target, put(client, target, {"state": "missed"}), 200)["id"]
        for target in some_intakes(client, names)
    ]


# --- the contract file --------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_contract_check_passes_with_the_therapy_and_daily_log_routes():
    assert check.check_file(CONTRACT_PATH) == []
    files, problems = check.discover(check.DEFAULT_ROOT)
    assert CONTRACT_PATH in files
    assert problems == []


def _keys(node: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        found |= set(node)
        for child in node.values():
            found |= _keys(child)
    elif isinstance(node, list):
        for child in node:
            found |= _keys(child)
    return found


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_no_schema_states_a_mapping_the_repository_does_not_state():
    """docs/omop/drug-exposure-mapping.md:55 exports an intake event only through
    `intake_event_to_omop_drug_exposure`, which no route calls, and exports no therapy
    (Q147); no file maps a session or a cadence to FHIR (Q1820, Q1821)."""
    schemas = CONTRACT["components"]["schemas"]
    for name, schema in schemas.items():
        assert schema.get("x-mapping") == "none", name
    assert not _keys(CONTRACT) & {"x-fhir", "x-omop", "x-coded", "x-code-system"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_enums_are_the_choices_of_the_models_and_the_facets():
    from protocols.facets import BASES, PROVENANCES

    schemas = CONTRACT["components"]["schemas"]
    states = [*IntakeState.values]
    assert schemas["TherapySession"]["properties"]["state"]["enum"] == [*states, None]
    assert schemas["IntakeState"]["properties"]["state"]["enum"] == states
    assert schemas["SessionStateRequest"]["properties"]["state"]["enum"] == states
    assert schemas["IntakeStateRequest"]["properties"]["state"]["enum"] == states
    for name in ("Cadence", "CadenceInput"):
        assert schemas[name]["properties"]["mode"]["enum"] == list(MODES)
    dose = schemas["Dose"]["properties"]
    assert dose["basis"]["enum"] == list(BASES)
    assert dose["provenance"]["enum"] == ["", *PROVENANCES]


# --- routes -------------------------------------------------------------------------

M04_ROUTES = (
    (PREFIX, protocol_urls.urlpatterns),
    (DAILY_PREFIX, daily_log_urls.urlpatterns),
)


def served_routes() -> list[tuple[str, list[URLPattern]]]:
    """The routes of the two URL files, without the protocol routes of the M03 contract."""
    return [
        (
            prefix,
            [
                pattern
                for pattern in patterns
                if pattern.callback.view_class.__module__ != "protocols.views"  # type: ignore[attr-defined]
            ],
        )
        for prefix, patterns in M04_ROUTES
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_every_route_and_method_is_in_the_contract_or_pending():
    assert route_differences(CONTRACT, PENDING, served_routes()) == []
    assert set(CONTRACT["paths"]) == DESCRIBED
    assert (
        len(served_routes()[0][1]) == 5 + 7
    )  # five therapy, seven nutrition, exercise
    assert len(served_routes()[1][1]) == 6
    assert len(PENDING) == 0


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_each_route_is_served_by_its_view_under_its_prefix():
    for prefix, patterns in served_routes():
        for pattern in patterns:
            target = _contract_path(prefix, str(pattern.pattern))
            found = resolve(_concrete(target)).func
            assert found.view_class is pattern.callback.view_class, target  # type: ignore[attr-defined]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_route_added_without_a_contract_entry_is_named():
    added = path(
        "therapies/<int:pk>/archive/", therapy_views.TherapyDetailView.as_view()
    )
    routes = served_routes()
    routes[0] = (PREFIX, [*routes[0][1], added])
    assert route_differences(CONTRACT, PENDING, routes) == [
        f"GET {PREFIX}therapies/{{pk}}/archive/: neither in the contract nor pending"
    ]
    today = path("tomorrow/", daily_log_urls.daily_log_views.TodayView.as_view())
    routes = served_routes()
    routes[1] = (DAILY_PREFIX, [*routes[1][1], today])
    assert route_differences(CONTRACT, PENDING, routes) == [
        f"GET {DAILY_PREFIX}tomorrow/: neither in the contract nor pending"
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_deleted_route_or_method_is_named():
    no_route = copy.deepcopy(CONTRACT)
    del no_route["paths"][TODAY]
    assert route_differences(no_route, PENDING, served_routes()) == [
        f"GET {TODAY}: neither in the contract nor pending"
    ]
    no_method = copy.deepcopy(CONTRACT)
    del no_method["paths"][SESSIONS]["post"]
    assert route_differences(no_method, PENDING, served_routes()) == [
        f"POST {SESSIONS}: neither in the contract nor pending"
    ]
    wrong = copy.deepcopy(CONTRACT)
    wrong["paths"][INTAKE_STATE]["get"] = wrong["paths"][INTAKE_STATE]["post"]
    assert route_differences(wrong, PENDING, served_routes()) == [
        f"GET {INTAKE_STATE}: not served by the route"
    ]
    dead = copy.deepcopy(CONTRACT)
    dead["paths"][PREFIX + "therapies/{pk}/archive/"] = dead["paths"][THERAPY]
    assert route_differences(dead, PENDING, served_routes()) == [
        f"{PREFIX}therapies/{{pk}}/archive/: the contract path does not resolve to a route",
        f"GET {PREFIX}therapies/{{pk}}/archive/: not served by the route",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_pending_route_that_is_not_served_or_is_described_is_named():
    gone = {**PENDING, PREFIX + "nutrition/archive/": {"get"}}
    assert route_differences(CONTRACT, gone, served_routes()) == [
        f"GET {PREFIX}nutrition/archive/: not served by the route"
    ]
    twice = {**PENDING, SESSION_STATE: {"post"}}
    assert route_differences(CONTRACT, twice, served_routes()) == [
        f"{SESSION_STATE}: in the contract and still listed as pending"
    ]
    fewer = copy.deepcopy(CONTRACT)
    del fewer["paths"][PREFIX + "nutrition/tdee/"]
    assert route_differences(fewer, PENDING, served_routes()) == [
        f"GET {PREFIX}nutrition/tdee/: neither in the contract nor pending"
    ]


# --- drift is named -----------------------------------------------------------------


def drift_lines(
    contract: dict[str, Any], method: str, target: str, resp: Response
) -> list[str]:
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(contract, method, target, resp.status_code, resp.json())
    return str(caught.value).splitlines()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_response_property_names_the_endpoint_and_the_property(owner):
    tid = a_therapy(owner)["id"]
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["Therapy"]
    del schema["properties"]["cadence"]
    schema["required"].remove("cadence")
    target = url(THERAPY, pk=tid)
    assert drift_lines(drifted, "GET", target, owner.get(target)) == [
        f"GET {target} -> 200: response drifts from the contract:",
        "  $.cadence: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_added_required_property_names_the_endpoint_and_the_property(owner):
    drifted = copy.deepcopy(CONTRACT)
    schema = drifted["components"]["schemas"]["TherapyType"]
    schema["properties"]["archived"] = {"type": "boolean"}
    schema["required"].append("archived")
    a_type(owner)
    assert drift_lines(drifted, "GET", TYPES, owner.get(TYPES)) == [
        f"GET {TYPES} -> 200: response drifts from the contract:",
        "  $[0].archived: required property is missing",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_changed_property_type_names_the_endpoint_and_the_property(owner):
    some_marks(owner, ["TEST item"])
    drifted = copy.deepcopy(CONTRACT)
    drifted["components"]["schemas"]["DailyIntake"]["properties"]["id"] = {
        "type": "string"
    }
    target = f"{INTAKES}?date={DAY.isoformat()}"
    assert drift_lines(drifted, "GET", INTAKES, owner.get(target)) == [
        f"GET {INTAKES} -> 200: response drifts from the contract:",
        "  $.groups[0].intakes[0].id: expected string, got integer",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_undeclared_status_names_the_endpoint_and_the_status(other):
    drifted = copy.deepcopy(CONTRACT)
    del drifted["paths"][THERAPY]["get"]["responses"]["404"]
    target = url(THERAPY, pk=UNKNOWN)
    response = other.get(target)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", target, response.status_code, response.json()
        )
    assert str(caught.value) == (
        f"GET {target} -> 404: status 404 is not in the contract (documented: 200, 401)"
    )


# --- therapy types ------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_therapy_types_list_and_create_follow_the_contract(owner, other):
    assert matches("GET", TYPES, owner.get(TYPES), 200) == []
    made = a_type(owner)
    bare = matches("POST", TYPES, post(owner, TYPES, {"name": "TEST bare"}), 201)
    assert bare["parameters"] == []
    assert [t["id"] for t in matches("GET", TYPES, owner.get(TYPES), 200)] == [
        made["id"],
        bare["id"],
    ]
    assert matches("GET", TYPES, other.get(TYPES), 200) == []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_therapy_type_refusals_follow_the_contract(owner):
    a_type(owner)
    refused("POST", TYPES, post(owner, TYPES, {"name": "TEST type"}), "detail")
    refused("POST", TYPES, post(owner, TYPES, {}), "detail")
    refused("POST", TYPES, post(owner, TYPES, []), "detail")
    refused(
        "POST",
        TYPES,
        post(
            owner,
            TYPES,
            {"name": "x", "parameters": [{"name": "p", "unit": "u", "min": "1"}]},
        ),
        "detail",
    )
    parse = owner.post(TYPES, data="{", content_type="application/json")
    refused("POST", TYPES, parse, "detail")


# --- therapies ----------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_therapies_list_create_and_detail_follow_the_contract(owner, other):
    assert matches("GET", THERAPIES, owner.get(THERAPIES), 200) == []
    made = a_therapy(owner)
    assert made["values"] == [
        {"parameter": "TEST param", "value": "1.5", "unit": "TEST-unit"}
    ]
    listed = matches("GET", THERAPIES, owner.get(THERAPIES), 200)
    assert [t["id"] for t in listed] == [made["id"]]
    target = url(THERAPY, pk=made["id"])
    assert matches("GET", target, owner.get(target), 200) == made
    matches("GET", target, other.get(target), 404)
    gone = url(THERAPY, pk=UNKNOWN)
    matches("GET", gone, owner.get(gone), 404)
    assert matches("GET", THERAPIES, other.get(THERAPIES), 200) == []
    weekly = a_therapy(
        owner,
        cadence={"mode": "days_of_week", "days_of_week": [1, 3], "times_per_day": 2},
    )
    assert weekly["cadence"]["days_of_week"] == [1, 3]
    spaced = a_therapy(owner, cadence={"mode": "interval", "interval_days": 3})
    assert spaced["cadence"]["interval_days"] == 3 and spaced["values"] != []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_therapy_refusals_follow_the_contract(owner, other):
    kind = a_type(owner)["id"]
    ok = {"therapy_type": kind, "cadence": DAILY, "start_date": DAY.isoformat()}
    refused(
        "POST",
        THERAPIES,
        post(owner, THERAPIES, {**ok, "start_date": "x"}),
        "start_date",
    )
    refused(
        "POST",
        THERAPIES,
        post(owner, THERAPIES, {**ok, "therapy_type": "1"}),
        "therapy_type",
    )
    refused("POST", THERAPIES, post(other, THERAPIES, ok), "therapy_type")
    refused(
        "POST",
        THERAPIES,
        post(owner, THERAPIES, {**ok, "cadence": {"mode": "x"}}),
        "detail",
    )
    refused(
        "POST", THERAPIES, post(owner, THERAPIES, {**ok, "cadence": None}), "detail"
    )
    wrong_unit = [{"parameter": "TEST param", "value": "1", "unit": "other"}]
    refused(
        "POST",
        THERAPIES,
        post(owner, THERAPIES, {**ok, "values": wrong_unit}),
        "detail",
    )
    refused("POST", THERAPIES, post(owner, THERAPIES, []), "detail")


# --- therapy sessions ---------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_therapy_sessions_create_and_list_follow_the_contract(owner):
    tid, made = some_sessions(owner, days=2)
    assert [s["state"] for s in made] == [None, None]
    assert all(s["state_set_at"] is None for s in made)
    target = url(SESSIONS, pk=tid)
    again = matches(
        "POST",
        target,
        post(owner, target, {"from": DAY.isoformat(), "to": DAY.isoformat()}),
        200,
    )
    assert [s["id"] for s in again] == [made[0]["id"]]
    page = matches("GET", target, owner.get(target), 200)
    assert page["count"] == 2 and page["next"] is None
    small = matches("GET", target, owner.get(target, {"page_size": 1}), 200)
    assert small["next"] is not None and len(small["results"]) == 1
    marked = matches(
        "POST",
        url(SESSION_STATE, pk=made[0]["id"]),
        post(owner, url(SESSION_STATE, pk=made[0]["id"]), {"state": "done"}),
        200,
    )
    assert marked["state_set_at"] is not None
    assert (
        matches("GET", target, owner.get(target), 200)["results"][0]["state"] == "done"
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_therapy_sessions_404_400_follow_the_contract(owner, other):
    tid, _ = some_sessions(owner)
    target = url(SESSIONS, pk=tid)
    matches("GET", target, owner.get(target, {"page": 9}), 404)
    for client in (other, owner):
        missing = url(SESSIONS, pk=UNKNOWN if client is owner else tid)
        matches("GET", missing, client.get(missing), 404)
        matches("POST", missing, post(client, missing, {"from": "x"}), 404)
    window = {"from": DAY.isoformat(), "to": DAY.isoformat()}
    refused("POST", target, post(owner, target, {**window, "from": "x"}), "from")
    refused("POST", target, post(owner, target, {**window, "to": None}), "to")
    far = (NOW + timedelta(days=400)).isoformat()
    refused("POST", target, post(owner, target, {**window, "to": far}), "detail")
    refused("POST", target, post(owner, target, []), "detail")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_session_state_follows_the_contract(owner, other):
    _, made = some_sessions(owner, days=1)
    target = url(SESSION_STATE, pk=made[0]["id"])
    for state in ("partial", "skipped", "missed", "done"):
        assert (
            matches("POST", target, post(owner, target, {"state": state}), 200)["state"]
            == state
        )
    refused("POST", target, post(owner, target, {"state": "late"}), "detail")
    refused("POST", target, post(owner, target, {}), "detail")
    refused("POST", target, post(owner, target, []), "detail")
    matches("POST", target, post(other, target, {"state": "done"}), 404)
    missing = url(SESSION_STATE, pk=UNKNOWN)
    matches("POST", missing, post(owner, missing, {"state": "done"}), 404)


# --- the daily log ------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_daily_intakes_follow_the_contract(owner, other):
    day = {"date": DAY.isoformat()}
    empty = matches("GET", INTAKES, owner.get(INTAKES, day), 200)
    assert empty["groups"] == [] and empty["reminders"] == []
    targets = some_intakes(owner, ["TEST first", "TEST second"])
    body = matches("GET", INTAKES, owner.get(INTAKES, day), 200)
    rows = body["groups"][0]["intakes"]
    assert [(i["id"], i["mark_url"]) for i in rows] == [(None, t) for t in targets]
    assert [r["mark_url"] for r in body["reminders"]] == targets
    assert body["groups"][0]["intakes"][0]["dose"]["basis"] == "absolute"
    assert matches("GET", INTAKES, other.get(INTAKES, day), 200)["groups"] == []
    refused("GET", INTAKES, owner.get(INTAKES), "date")
    refused("GET", INTAKES, owner.get(INTAKES, {"date": "31/01/2026"}), "date")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_both_lists_name_what_has_no_schedule(owner, other):
    day = {"date": DAY.isoformat()}
    pid = started(
        owner,
        [
            {"name": "TEST free", "schedule": "TEST words"},
            {"name": "TEST due", "cadence": DAILY},
        ],
    )
    expected = [
        {
            "protocol": pid,
            "protocol_title": "TEST protocol",
            "intervention_key": "0",
            "intervention": "TEST free",
            "schedule": "TEST words",
        }
    ]
    intakes = matches("GET", INTAKES, owner.get(INTAKES, day), 200)
    assert (intakes["no_schedule"], intakes["has_schedule"]) == (expected, True)
    today = matches("GET", TODAY, owner.get(TODAY, day), 200)
    assert today["no_schedule"] == expected
    assert [item["name"] for item in today["items"]] == ["TEST due"]
    nothing = matches("GET", INTAKES, other.get(INTAKES, day), 200)
    assert (nothing["no_schedule"], nothing["has_schedule"]) == ([], False)
    assert matches("GET", TODAY, other.get(TODAY, day), 200)["no_schedule"] == []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_per_body_weight_dose_has_a_null_absolute_dose(owner):
    weight = {
        "name": "TEST weight",
        "amount": "1",
        "unit": "mg/kg",
        "basis": "per_body_weight",
        "provenance": "human-derived",
        "provenance_source": "TEST-SOURCE",
        "cadence": DAILY,
    }
    started(owner, [weight])
    result = matches("GET", INTAKES, owner.get(INTAKES, {"date": DAY.isoformat()}), 200)
    dose = result["groups"][0]["intakes"][0]["dose"]
    assert dose["absolute_dose"] is None and dose["provenance"] == "human-derived"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_an_intake_is_marked_and_cleared_by_its_address(owner, other):
    (target,) = some_intakes(owner, ["TEST a"])
    body = {"state": "partial", "amount": "2", "unit": "TEST-unit"}
    made = matches("PUT", target, put(owner, target, body), 200)
    assert (made["amount"], made["unit"]) == ("2", "TEST-unit")
    again = matches("PUT", target, put(owner, target, {"state": "skipped"}), 200)
    assert again == {"id": made["id"], "state": "skipped", "amount": None, "unit": ""}
    cleared = owner.delete(target)
    assert (cleared.status_code, cleared.content) == (204, b"")
    for wrong in ({"state": "late"}, {"state": "done", "x": 1}, []):
        refused("PUT", target, put(owner, target, wrong), "detail")
    for day, key in (("x", "date"), ("2026-02-03", "detail"), ("2024-01-01", "detail")):
        moved = target.replace(DAY.isoformat(), day)
        refused("PUT", moved, put(owner, moved, {"state": "done"}), key)
        refused("DELETE", moved, owner.delete(moved), key)
    not_due = target.replace(DAY.isoformat(), "2026-01-04")
    for client, missing in ((other, target), (owner, not_due)):
        matches("PUT", missing, put(client, missing, {"state": "done"}), 404)
        matches("DELETE", missing, client.delete(missing), 404)
    assert not IntakeEvent.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_second_mark_after_a_plan_change_is_a_409_with_the_address(
    owner, monkeypatch
):
    monkeypatch.setattr(timezone, "now", lambda: CHANGED)
    day = {"date": NOW.isoformat()}
    pid = started(
        owner,
        [{"name": "TEST a", "amount": "1", "unit": "TEST-unit", "cadence": DAILY}],
    )

    def target(version: int) -> str:
        names = {"protocol": pid, "version": version, "key": 0, "occurrence": 1}
        return url(INTAKE_MARK, day=NOW.isoformat(), **names)

    def change(**fields: Any) -> None:
        body = {"reason": "TEST", **fields}
        assert owner.patch(f"{PREFIX}{pid}/", body, format="json").status_code == 200

    def flags() -> list[tuple[str, bool]]:
        groups = matches("GET", INTAKES, owner.get(INTAKES, day), 200)["groups"]
        rows = [row for group in groups for row in group["intakes"]]
        return [(r["mark_url"], r["marked_before_change"]) for r in rows]

    matches("PUT", target(1), put(owner, target(1), {"state": "done"}), 200)
    change(
        interventions=[
            {"name": "TEST a", "amount": "2", "unit": "TEST-unit", "cadence": DAILY}
        ]
    )
    refusal = put(owner, target(2), {"state": "done"})
    body = matches("PUT", target(2), refusal, 409)
    assert body["mark_url"] == target(1)
    assert IntakeEvent.objects.count() == 1
    assert flags() == [(target(1), False)]
    change(state="paused")
    assert flags() == [(target(1), True)]


def a_group(target: str) -> dict[str, Any]:
    """The body that marks the intake at `target` as a group of one."""
    protocol, version, key, day, occurrence = (
        target.removeprefix(INTAKES).strip("/").split("/")
    )
    numbers = {
        "protocol": int(protocol),
        "version": int(version),
        "key": int(key),
        "occurrence": int(occurrence),
    }
    return {"date": day, "items": [numbers]}


def delete(client: APIClient, target: str, body: Any = None) -> Response:
    response: Response = client.delete(target, body, format="json")
    return response


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_group_of_intakes_is_marked_and_undone_by_the_contract(owner, other):
    (target,) = some_intakes(owner, ["TEST a"])
    body = a_group(target)
    made = matches("POST", INTAKE_GROUP, post(owner, INTAKE_GROUP, body), 200)
    assert made["items"] == body["items"] and made["marked_at"] is not None
    again = matches("POST", INTAKE_GROUP, post(owner, INTAKE_GROUP, body), 200)
    assert (again["items"], again["marked_at"]) == ([], None)
    for method, call, sent in (("POST", post, body), ("DELETE", delete, made)):
        for wrong, key in (
            ({**sent, "items": []}, "detail"),
            ({**sent, "x": 1}, "detail"),
            ({**sent, "date": "x"}, "date"),
            ({**sent, "date": "2026-02-03"}, "detail"),
        ):
            refused(method, INTAKE_GROUP, call(owner, INTAKE_GROUP, wrong), key)
        matches(method, INTAKE_GROUP, call(other, INTAKE_GROUP, sent), 404)
    unclear = delete(owner, INTAKE_GROUP, {**made, "marked_at": "x"})
    refused("DELETE", INTAKE_GROUP, unclear, "marked_at")
    cleared = matches("DELETE", INTAKE_GROUP, delete(owner, INTAKE_GROUP, made), 200)
    assert cleared["items"] == body["items"]
    assert not IntakeEvent.objects.exists()


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_intake_state_follows_the_contract(owner, other):
    first, second, third = some_marks(owner, ["TEST a", "TEST b", "TEST c"])
    target = url(INTAKE_STATE, pk=first)
    plain = matches("POST", target, post(owner, target, {"state": "skipped"}), 200)
    assert plain == {"id": first, "state": "skipped", "amount": None, "unit": ""}
    target = url(INTAKE_STATE, pk=second)
    body = {"state": "partial", "amount": "2", "unit": "TEST-unit"}
    with_amount = matches("POST", target, post(owner, target, body), 200)
    assert with_amount["unit"] == "TEST-unit" and with_amount["amount"] is not None
    target = url(INTAKE_STATE, pk=third)
    refused("POST", target, post(owner, target, {"state": "late"}), "detail")
    refused("POST", target, post(owner, target, {"state": "done", "x": 1}), "detail")
    refused(
        "POST", target, post(owner, target, {"state": "done", "amount": "1"}), "detail"
    )
    refused(
        "POST",
        target,
        post(owner, target, {"state": "skipped", "amount": "1", "unit": "u"}),
        "detail",
    )
    refused("POST", target, post(owner, target, []), "detail")
    matches("POST", target, post(other, target, {"state": "done"}), 404)
    missing = url(INTAKE_STATE, pk=UNKNOWN)
    matches("POST", missing, post(owner, missing, {"state": "done"}), 404)
    assert IntakeEvent.objects.get(pk=third).state == "missed"
    IntakeEvent.objects.filter(pk=third).update(
        state=None, state_set_by=None, state_set_at=None
    )
    matches("POST", target, post(owner, target, {"state": "done"}), 404)
    assert IntakeEvent.objects.get(pk=third).state is None


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_today_follows_the_contract(owner, other):
    day = {"date": DAY.isoformat()}
    assert matches("GET", TODAY, owner.get(TODAY, day), 200)["items"] == []
    some_intakes(owner, ["TEST item"])
    _, made = some_sessions(owner, days=1)
    assert (
        owner.put(PREFIX + "exercise/profile/", EXERCISE, format="json").status_code
        == 200
    )
    items = matches("GET", TODAY, owner.get(TODAY, day), 200)["items"]
    assert [item["kind"] for item in items] == [
        "intake",
        "therapy_session",
        "exercise_session",
    ]
    assert items[1]["id"] == made[0]["id"] and items[1]["time"] is None
    assert items[2]["key"] == f"{DAY.isoformat()}/strength/1"
    assert matches("GET", TODAY, other.get(TODAY, day), 200)["items"] == []
    refused("GET", TODAY, owner.get(TODAY), "date")
    refused("GET", TODAY, owner.get(TODAY, {"date": "x"}), "date")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_daily_therapy_sessions_follow_the_contract(owner, other):
    tid, made = some_sessions(owner, days=2)
    one = matches(
        "GET", DAILY_SESSIONS, owner.get(DAILY_SESSIONS, {"date": DAY.isoformat()}), 200
    )
    assert one["from"] == one["to"] == DAY.isoformat() and one["count"] == 1
    assert one["therapies"][str(tid)]["values"][0]["value"] == "1.5"
    assert len(one["reminders"]) == 1
    span = {"from": DAY.isoformat(), "to": (DAY + timedelta(days=1)).isoformat()}
    both = matches("GET", DAILY_SESSIONS, owner.get(DAILY_SESSIONS, span), 200)
    assert [s["id"] for s in both["sessions"]] == [s["id"] for s in made]
    paged = matches(
        "GET", DAILY_SESSIONS, owner.get(DAILY_SESSIONS, {**span, "page_size": 1}), 200
    )
    assert paged["next"] is not None and paged["count"] == 2
    matches("GET", DAILY_SESSIONS, owner.get(DAILY_SESSIONS, {**span, "page": 9}), 404)
    empty = matches("GET", DAILY_SESSIONS, other.get(DAILY_SESSIONS, span), 200)
    assert empty["sessions"] == [] and empty["therapies"] == {}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_daily_therapy_session_refusals_follow_the_contract(owner):
    day, later = DAY.isoformat(), (DAY + timedelta(days=40)).isoformat()
    for query in (
        {},
        {"date": day, "from": day, "to": day},
        {"from": day},
        {"date": "x"},
        {"from": day, "to": "x"},
        {"from": later, "to": day},
        {"from": day, "to": later},
    ):
        body = matches("GET", DAILY_SESSIONS, owner.get(DAILY_SESSIONS, query), 400)
        assert len(body) == 1, (query, body)


# --- 401, 403 and 429 ---------------------------------------------------------------

ANONYMOUS_CASES = [
    ("GET", TYPES),
    ("POST", TYPES),
    ("GET", THERAPIES),
    ("POST", THERAPIES),
    ("GET", THERAPY),
    ("GET", SESSIONS),
    ("POST", SESSIONS),
    ("POST", SESSION_STATE),
    ("GET", TODAY),
    ("GET", INTAKES),
    ("POST", INTAKE_GROUP),
    ("DELETE", INTAKE_GROUP),
    ("POST", INTAKE_STATE),
    ("PUT", INTAKE_MARK),
    ("DELETE", INTAKE_MARK),
    ("GET", DAILY_SESSIONS),
]


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), ANONYMOUS_CASES)
def test_anonymous_requests_are_401(method, template):
    names = {"protocol": 1, "version": 1, "key": 0, "occurrence": 1}
    target = url(template, pk=1, day=DAY.isoformat(), **names)

    def asked(client: APIClient) -> Response:
        response: Response = getattr(client, method.lower())(target, {}, format="json")
        return response

    body = matches(method, target, asked(APIClient()), 401)
    assert set(body) == {"detail"}
    bad = APIClient()
    bad.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    invalid = matches(method, target, asked(bad), 401)
    assert {"detail", "code", "messages"} <= set(invalid)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_browser_session_without_a_csrf_token_is_403_before_anything_is_read(
    owner, owner_user
):
    _, made = some_sessions(owner, days=1)
    (marked,) = some_marks(owner, ["TEST item"])
    (target,) = some_intakes(owner, ["TEST other"])
    browser = session_client(owner_user)
    cases = [
        (TYPES, 1, {"name": "TEST csrf"}),
        (THERAPIES, 1, {}),
        (SESSIONS, UNKNOWN, {}),
        (SESSION_STATE, made[0]["id"], {"state": "done"}),
        (INTAKE_STATE, marked, {"state": "done"}),
    ]
    for method, response in (
        ("PUT", put(browser, target, {"state": "done"})),
        ("DELETE", browser.delete(target)),
    ):
        refusal = matches(method, target, response, 403)
        assert refusal["detail"].startswith("CSRF")
    for method, response in (
        ("POST", post(browser, INTAKE_GROUP, a_group(target))),
        ("DELETE", delete(browser, INTAKE_GROUP, a_group(target))),
    ):
        refusal = matches(method, INTAKE_GROUP, response, 403)
        assert refusal["detail"].startswith("CSRF")
    for template, pk, body in cases:
        target = url(template, pk=pk)
        response = matches("POST", template, post(browser, target, body), 403)
        assert response["detail"].startswith("CSRF")
    assert IntakeEvent.objects.get().state == "missed"


def throttle(monkeypatch, scope: str) -> None:
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {scope: "1/min"})


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_creating_sessions_is_rate_limited_per_user(owner, monkeypatch):
    tid = a_therapy(owner)["id"]
    throttle(monkeypatch, "therapy_sessions")
    target = url(SESSIONS, pk=tid)
    window = {"from": DAY.isoformat(), "to": DAY.isoformat()}
    matches("POST", target, post(owner, target, window), 200)
    limited = post(owner, target, window)
    assert set(matches("POST", target, limited, 429)) == {"detail"}
    assert limited["Retry-After"].isdigit()
    matches("GET", target, owner.get(target), 200)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_marking_an_intake_is_rate_limited_per_user(owner, monkeypatch):
    first, second = some_marks(owner, ["TEST a", "TEST b"])
    (target,) = some_intakes(owner, ["TEST c"])
    cache.clear()
    throttle(monkeypatch, "intake_state")
    by_id = url(INTAKE_STATE, pk=first)
    matches("POST", by_id, post(owner, by_id, {"state": "done"}), 200)
    by_id = url(INTAKE_STATE, pk=second)
    for method, tried, limited in (
        ("POST", by_id, post(owner, by_id, {"state": "done"})),
        ("PUT", target, put(owner, target, {"state": "done"})),
        ("DELETE", target, owner.delete(target)),
        ("POST", INTAKE_GROUP, post(owner, INTAKE_GROUP, a_group(target))),
        ("DELETE", INTAKE_GROUP, delete(owner, INTAKE_GROUP, a_group(target))),
    ):
        assert set(matches(method, tried, limited, 429)) == {"detail"}
        assert limited["Retry-After"].isdigit()
    states = IntakeEvent.objects.order_by("pk").values_list("state", flat=True)
    assert list(states) == ["done", "missed"]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_today_and_daily_sessions_are_rate_limited_per_user(owner, monkeypatch):
    day = {"date": DAY.isoformat()}
    for target, scope in (
        (TODAY, "daily_today"),
        (DAILY_SESSIONS, "daily_therapy_sessions"),
    ):
        cache.clear()
        throttle(monkeypatch, scope)
        matches("GET", target, owner.get(target, day), 200)
        limited = owner.get(target, day)
        assert set(matches("GET", target, limited, 429)) == {"detail"}
        assert limited["Retry-After"].isdigit()


# --- the statuses -------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the `matches(...)` calls above, and its call are updated. The nutrition and exercise routes
    have their own list in test_contract_m04_nutrition_exercise.py."""
    listed = {
        (method.upper(), target, int(status))
        for target, item in CONTRACT["paths"].items()
        if "/nutrition/" not in target and "/exercise/" not in target
        for method, operation in item.items()
        if method in check.METHODS
        for status in operation["responses"]
    }
    assert listed == CALLED


CALLED = {
    ("GET", TYPES, 200),
    ("GET", TYPES, 401),
    ("POST", TYPES, 201),
    ("POST", TYPES, 400),
    ("POST", TYPES, 401),
    ("POST", TYPES, 403),
    ("GET", THERAPIES, 200),
    ("GET", THERAPIES, 401),
    ("POST", THERAPIES, 201),
    ("POST", THERAPIES, 400),
    ("POST", THERAPIES, 401),
    ("POST", THERAPIES, 403),
    ("GET", THERAPY, 200),
    ("GET", THERAPY, 401),
    ("GET", THERAPY, 404),
    ("GET", SESSIONS, 200),
    ("GET", SESSIONS, 401),
    ("GET", SESSIONS, 404),
    ("POST", SESSIONS, 200),
    ("POST", SESSIONS, 400),
    ("POST", SESSIONS, 401),
    ("POST", SESSIONS, 403),
    ("POST", SESSIONS, 404),
    ("POST", SESSIONS, 429),
    ("POST", SESSION_STATE, 200),
    ("POST", SESSION_STATE, 400),
    ("POST", SESSION_STATE, 401),
    ("POST", SESSION_STATE, 403),
    ("POST", SESSION_STATE, 404),
    ("GET", TODAY, 200),
    ("GET", TODAY, 400),
    ("GET", TODAY, 401),
    ("GET", TODAY, 429),
    ("GET", INTAKES, 200),
    ("GET", INTAKES, 400),
    ("GET", INTAKES, 401),
    ("POST", INTAKE_GROUP, 200),
    ("POST", INTAKE_GROUP, 400),
    ("POST", INTAKE_GROUP, 401),
    ("POST", INTAKE_GROUP, 403),
    ("POST", INTAKE_GROUP, 404),
    ("POST", INTAKE_GROUP, 429),
    ("DELETE", INTAKE_GROUP, 200),
    ("DELETE", INTAKE_GROUP, 400),
    ("DELETE", INTAKE_GROUP, 401),
    ("DELETE", INTAKE_GROUP, 403),
    ("DELETE", INTAKE_GROUP, 404),
    ("DELETE", INTAKE_GROUP, 429),
    ("POST", INTAKE_STATE, 200),
    ("POST", INTAKE_STATE, 400),
    ("POST", INTAKE_STATE, 401),
    ("POST", INTAKE_STATE, 403),
    ("POST", INTAKE_STATE, 404),
    ("POST", INTAKE_STATE, 429),
    ("PUT", INTAKE_MARK, 200),
    ("PUT", INTAKE_MARK, 400),
    ("PUT", INTAKE_MARK, 401),
    ("PUT", INTAKE_MARK, 403),
    ("PUT", INTAKE_MARK, 404),
    ("PUT", INTAKE_MARK, 409),
    ("PUT", INTAKE_MARK, 429),
    ("DELETE", INTAKE_MARK, 204),
    ("DELETE", INTAKE_MARK, 400),
    ("DELETE", INTAKE_MARK, 401),
    ("DELETE", INTAKE_MARK, 403),
    ("DELETE", INTAKE_MARK, 404),
    ("DELETE", INTAKE_MARK, 429),
    ("GET", DAILY_SESSIONS, 200),
    ("GET", DAILY_SESSIONS, 400),
    ("GET", DAILY_SESSIONS, 401),
    ("GET", DAILY_SESSIONS, 404),
    ("GET", DAILY_SESSIONS, 429),
}

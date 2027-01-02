# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M05 contract, part 1: the plan and its setting (openspec/contracts/m05/api.json).

Its closed lists and its keys are compared with the engine in backend/planning/, and the
two invented answers in fixtures/m05/ and the real answers of both routes with the
contract. What the setting does is tested in test_planner_setting.py.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from copy import deepcopy
from dataclasses import fields
from pathlib import Path
from typing import Any

import pytest
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Sex, User
from core.models import GetbasedFlag
from planning import due, inputs, panel, projection, selectors
from planning.models import PreparationKind, RuleArea
from protocols.facets import PHASES
from terminology.models import ReviewVerdict, RowOrigin
from tests.contracts import (
    assert_matches_contract,
    check,
    load_contract,
    response_drifts,
)
from tests.reviewed import CONTESTED, RESOLVED
from tests.test_planning_inputs import (
    NOON,
    add_version,
    from_getbased,
    marker,
    measure,
    person,
    preparation,
    protocol,
    result,
    rule,
    substance,
    take,
    waiting_rule,
)

CONTRACT = load_contract(check.DEFAULT_ROOT / "m05" / "api.json")
SCHEMAS = CONTRACT["components"]["schemas"]
EXAMPLES = Path(__file__).parent / "fixtures" / "m05"
PLAN = "/api/planner/plan/"
SETTING = "/api/planner/setting/"
SERVED = {PLAN: {"get"}, SETTING: {"get", "put"}}
# A path here waits for its route, which moves it to SERVED.
PENDING: dict[str, set[str]] = {}
STATUSES = {
    (PLAN, "get"): {"200", "400", "401", "429"},
    (SETTING, "get"): {"200", "401", "429"},
    (SETTING, "put"): {"200", "400", "401", "403", "429"},
}
GAP_CODES = (*panel.GAPS, due.UNDATED_RESULT, due.UNCONFIRMED_RESULT)
KINDS = tuple(PreparationKind.values)
TYPES = projection.TYPES
CLOSED_LISTS: dict[str, tuple[str, ...]] = {
    "GapCode": GAP_CODES,
    "ReasonCode": panel.REASONS,
    "ReasonType": TYPES,
    "Status": due.STATUSES,
    "Phase": PHASES,
    "RequirementKind": KINDS,
    "Origin": tuple(RowOrigin.values),
    "Area": tuple(RuleArea.values),
}
# (schema, property): the values it may hold; None = null is allowed.
INLINE_LISTS: dict[tuple[str, str], set[str | None]] = {
    ("AppliesTo", "sex"): {*Sex.values, None},
    ("Review", "verdict"): set(ReviewVerdict.values),
    ("LastResult", "validation_state"): {str(s) for s in due.VALID_STATES},
    ("LastResult", "flag"): {*GetbasedFlag.values, None},
    ("Gap", "profile_field"): {panel.DATE_OF_BIRTH, panel.SEX, None},
}


def example(name: str) -> Any:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def plan_drifts(body: Any, contract: dict[str, Any] = CONTRACT) -> list[str]:
    return response_drifts(contract, "GET", PLAN, 200, body)


def nodes(value: Any) -> Iterator[dict[str, Any]]:
    """Every object of a JSON value, the value itself included."""
    if isinstance(value, dict):
        yield value
    for child in value.values() if isinstance(value, dict) else value:
        if isinstance(child, dict | list):
            yield from nodes(child)


# --- the file ---------------------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_every_schema_states_that_it_has_no_mapping():
    for name, schema in SCHEMAS.items():
        stated = {k: v for k, v in schema.items() if k.startswith("x-")}
        assert stated == {"x-mapping": "none"}, name


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_every_loinc_code_names_its_system():
    found = [
        (name, schema["properties"]["loinc_code"])
        for name, schema in SCHEMAS.items()
        if "loinc_code" in schema.get("properties", {})
    ]
    assert {name for name, _ in found} == {"Analyte", "Gap"}
    for name, value in found:
        assert value["x-code-system"] == "http://loinc.org", name


def test_every_key_is_always_there_and_no_other_is():
    """Only the 401 body differs: the framework adds keys for a token that is not valid."""
    for name, schema in SCHEMAS.items():
        if schema["type"] == "object" and name != "AuthError":
            assert schema["required"] == list(schema["properties"]), name
            assert schema["additionalProperties"] is False, name


def test_no_answer_can_hold_a_user_id_an_email_a_birth_date_or_a_result_value():
    keys = {key for schema in SCHEMAS.values() for key in schema.get("properties", {})}
    refused = {"user", "user_id", "owner", "owner_id", "email", "value", "unit"}
    assert not keys & (refused | {"date_of_birth", "birth_date"})


def test_each_path_is_served_or_pending():
    described = {
        path: set(operations) & check.METHODS
        for path, operations in CONTRACT["paths"].items()
    }
    assert described == SERVED | PENDING
    for path in SERVED:
        assert resolve(path)
    for path in PENDING:
        with pytest.raises(Resolver404):
            resolve(path)


def test_each_method_lists_its_refusals():
    for (path, method), statuses in STATUSES.items():
        assert set(CONTRACT["paths"][path][method]["responses"]) == statuses


# --- the engine -------------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("name", CLOSED_LISTS)
def test_each_closed_list_is_the_one_of_the_code(name: str):
    assert SCHEMAS[name]["enum"] == list(CLOSED_LISTS[name])


def test_no_other_closed_list_exists():
    named = {name for name, schema in SCHEMAS.items() if "enum" in schema}
    inline = {
        (name, key): set(value["enum"])
        for name, schema in SCHEMAS.items()
        for key, value in schema.get("properties", {}).items()
        if "enum" in value
    }
    assert named == set(CLOSED_LISTS)
    assert inline == INLINE_LISTS


def _keys(*classes: type) -> set[str]:
    return {field.name for cls in classes for field in fields(cls)}


ENGINE_KEYS = {
    "Analyte": _keys(inputs.Analyte),
    "Substance": _keys(inputs.Substance),
    "InterventionRef": _keys(panel.InterventionRef),
    "AppliesTo": _keys(inputs.AppliesTo),
    "Source": _keys(inputs.Source),
    "Review": _keys(inputs.Review),
    # The marker and the substance are in the item and in the reason; the interval used
    # is in the reason, and so is the day the rule starts to count.
    "Rule": _keys(inputs.Rule)
    - {"analyte", "substance", "interval_days_start", "interval_days"}
    - {"active_since", "first_active_on"},
    # The page names the protocol, so the route sends its title with its id.
    "Reason": _keys(panel.Reason, due.DatedReason) - {"reason", "protocol_id"}
    | {"protocol", "type"},
    "Gap": _keys(panel.Gap, due.ResultGap),
    "Item": _keys(due.DueItem)
    | {"status", "due_on", "days_overdue"}
    | {"types", "requirements", "projected_dates"},
    "Requirement": _keys(selectors.Requirement),
    "ProjectedDate": _keys(projection.ProjectedDate),
}


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("name", ENGINE_KEYS)
def test_each_schema_has_the_keys_of_the_engine(name: str):
    assert set(SCHEMAS[name]["properties"]) == ENGINE_KEYS[name]


def test_a_contested_rule_has_no_place_for_an_interval_or_a_quotation():
    assert not set(SCHEMAS["Gap"]["properties"]) & {"interval_days", "quote", "rule"}


# --- the invented answers ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["plan", "plan_empty"])
def test_the_examples_match_the_contract(name: str):
    assert plan_drifts(example(name)) == []


def test_the_full_example_shows_every_code():
    body = example("plan")
    reasons = [reason for item in body["items"] for reason in item["reasons"]]
    asked = [need for item in body["items"] for need in item["requirements"]]
    assert {gap["code"] for gap in body["gaps"]} == set(GAP_CODES)
    assert {item["status"] for item in body["items"]} == set(due.STATUSES)
    assert {reason["code"] for reason in reasons} == set(panel.REASONS)
    assert {reason["type"] for reason in reasons} == set(TYPES)
    assert {reason["phase"] for reason in reasons} == {*PHASES, None}
    assert {need["kind"] for need in asked} == set(KINDS)


def test_the_first_reason_of_an_example_gives_its_status():
    for item in example("plan")["items"]:
        for key in ("status", "due_on", "days_overdue"):
            assert item[key] == item["reasons"][0][key]


def test_the_empty_example_is_what_the_engine_gives_without_protocol_and_rules():
    computed = panel.compute_panel(inputs.PlanInputs(protocols=(), analytes=()))
    body = example("plan_empty")
    assert body["items"] == list(computed.items) == []
    assert [gap["code"] for gap in body["gaps"]] == [gap.code for gap in computed.gaps]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_left_out_key_or_an_unknown_one_is_named_at_every_place():
    body = example("plan")
    for node in list(nodes(body)):
        for key in list(node):
            value = node.pop(key)
            assert any(key in line for line in plan_drifts(body)), key
            node[key] = value
        node["surprise"] = None
        assert any("surprise" in line for line in plan_drifts(body))
        del node["surprise"]
    assert plan_drifts(body) == []


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("name", "code"),
    [(name, code) for name, codes in CLOSED_LISTS.items() for code in codes],
)
def test_a_code_removed_from_the_contract_refuses_the_full_example(
    name: str, code: str
):
    changed = deepcopy(CONTRACT)
    changed["components"]["schemas"][name]["enum"].remove(code)
    assert any(code in line for line in plan_drifts(example("plan"), changed))


@pytest.mark.parametrize("days", [None, 0, 366])
def test_the_setting_tells_not_chosen_from_zero(days: int | None):
    body = {"window_days": days}
    for method in ("GET", "PUT"):
        assert response_drifts(CONTRACT, method, SETTING, 200, body) == []
    assert response_drifts(CONTRACT, "GET", SETTING, 200, {}) != []


def test_the_refusals_have_one_message_under_one_key():
    def drifts(method: str, path: str, status: int, *keys: str) -> list[str]:
        body = dict.fromkeys(keys, "Invented message.")
        return response_drifts(CONTRACT, method, path, status, body)

    assert drifts("GET", PLAN, 400, "as_of") == []
    assert drifts("GET", PLAN, 400, "detail") != []
    assert drifts("PUT", SETTING, 400, "window_days") == []
    assert drifts("PUT", SETTING, 400, "detail") == []
    assert drifts("PUT", SETTING, 400, "window_days", "detail") != []
    for (path, method), statuses in STATUSES.items():
        for status in statuses & {"401", "403", "429"}:
            assert drifts(method, path, int(status), "detail") == []


# --- the real answers of the plan route -------------------------------------------------- #


@pytest.fixture
def server_day(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(timezone, "now", lambda: NOON)


def answer(user: User | None, status: int = 200, **params: str) -> Any:
    """The body of a real answer, after its comparison with the contract."""
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    response = client.get(PLAN, params)
    assert response.status_code == status, response.content
    assert_matches_contract(CONTRACT, "GET", PLAN, status, response.json())
    return response.json()


def _gap_codes(body: Any) -> set[str]:
    return {gap["code"] for gap in body["gaps"]}


def _rule_reasons(body: Any) -> list[dict[str, Any]]:
    return [r for item in body["items"] for r in item["reasons"] if r["rule"]]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_person_without_a_protocol_gets_the_empty_example(server_day: None):
    assert answer(person()) == example("plan_empty")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_declared_tests_without_any_rule(server_day: None):
    owner, mark = person(), marker()
    items = (
        {"name": "Something"},
        measure("A", "safety", interval_days=90),
        measure("B", "efficacy"),
        measure("C", "baseline"),
        measure("C", "efficacy", interval_days=30, optional=True),
        measure("Z", "safety"),
    )
    marker("B"), marker("C")
    add_version(protocol(owner, *items), -9, "paused", *items)
    protocol(owner, *items)
    result(owner, mark, None)
    from_getbased(
        result(owner, mark, None, validation_state="entered"), "ai_read", -200
    )
    body = answer(owner)
    assert _gap_codes(body) == {
        *("no_safety_rules", "not_linked", "no_interval", "unknown_code"),
        *("undated_result", "unconfirmed_result"),
    }
    assert [item["status"] for item in body["items"]] == [
        *("overdue", "no_date", "to_do_now")
    ]
    assert body["items"][0]["projected_dates"]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_rules_that_are_confirmed_resolved_and_contested(server_day: None):
    owner, sub_a, sub_b = person(), substance("A"), substance("B")
    protocol(owner, take(sub_a), take(sub_b, phase=None))
    rule(sub_a, marker("A"), interval_days=40)
    rule(None, marker("A"), interval_days=50, origin="person", origin_tool="")
    rule(sub_b, marker("B"), **RESOLVED, interval_days_start=10)
    waiting_rule(sub_a, marker("C"), interval_days=60)
    for kind in ("fasting", "not_fasting", "instruction"):
        preparation(marker("A"), kind=kind)
    window = {"window_start": NOON.time(), "window_end": NOON.time().replace(hour=13)}
    preparation(marker("B"), kind="time_window", **window)
    preparation(marker("B"), kind="washout", substance=sub_a)

    body = answer(owner)

    assert _gap_codes(body) == {"rule_contested", "no_phase"}
    reviews = [r["rule"]["review"] for r in _rule_reasons(body)]
    assert [review["verdict"] for review in reviews] == [
        *("confirmed", "confirmed", "contested")
    ]
    assert reviews[-1]["resolved_by"] == "Test Person"
    assert reviews[-1]["resolved_on"] == "2026-01-03"
    assert [r["rule"]["origin_tool"] for r in _rule_reasons(body)].count(None) == 1
    asked = [need for item in body["items"] for need in item["requirements"]]
    assert {need["kind"] for need in asked} == set(KINDS)
    assert asked[3]["window_start"] == "12:00"
    assert asked[4]["substance"]["name"] == "Substance A"
    assert CONTESTED["review_text"] in {gap["review_text"] for gap in body["gaps"]}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_rules_by_age_and_sex_and_without_an_interval(server_day: None):
    sub_a = substance()
    rule(sub_a, marker("A"), age_min_years=30, age_max_years=40, interval_days=20)
    rule(sub_a, marker("A"), sex="F")
    known = person(date_of_birth=NOON.date().replace(year=1991), sex="F")
    unknown = person("two")
    excluded = person("three", date_of_birth=NOON.date().replace(year=2016), sex="M")
    for owner in (known, unknown, excluded):
        protocol(owner, take(sub_a))

    body = answer(known)
    assert _gap_codes(body) == {"no_safety_core"}
    given = [(r["interval_days"], r["gives_interval"]) for r in _rule_reasons(body)]
    assert given == [(20, True), (None, False)]
    assert [r["rule"]["applies_to"]["sex"] for r in _rule_reasons(body)] == [None, "F"]

    body = answer(unknown)
    missing = {gap["profile_field"] for gap in body["gaps"]} - {None}
    assert missing == {"date_of_birth", "sex"}
    assert "no_rule_for_person" in _gap_codes(body)

    body = answer(excluded)
    assert _gap_codes(body) == {"no_safety_core", "no_rule_for_person"}
    assert body["items"] == []


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_rules_of_every_area(server_day: None):
    owner, sub_a = person(), substance()
    protocol(owner, take(sub_a))
    for days, area in enumerate(RuleArea.values, start=20):
        rule(sub_a, marker(), area=area, interval_days=days)
        rule(None, marker("B"), area=area, interval_days=days)
        waiting_rule(sub_a, marker("C"), area=area)
    body = answer(owner)
    for item in body["items"]:
        assert [r["rule"]["area"] for r in item["reasons"]] == RuleArea.values
    assert [gap["area"] for gap in body["gaps"]] == RuleArea.values


def test_a_rule_without_an_interval_gives_no_date(server_day: None):
    owner, sub_a = person(), substance()
    protocol(owner, take(sub_a), take(substance("B")))
    rule(sub_a, marker())
    body = answer(owner)
    assert _gap_codes(body) == {
        *("no_safety_core", "no_rule_for_substance", "no_interval")
    }
    [item] = body["items"]
    assert (item["status"], item["due_on"]) == ("no_date", None)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_the_real_refusals_match_the_contract(
    server_day: None, monkeypatch: pytest.MonkeyPatch
):
    answer(None, 401)
    bad = APIClient()
    bad.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    refused = bad.get(PLAN)
    assert refused.status_code == 401
    assert_matches_contract(CONTRACT, "GET", PLAN, 401, refused.json())
    owner = person()
    answer(owner, 400, as_of="nope")
    answer(owner, 400, as_of="2026-03-04")
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "planner": "1/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    answer(owner, 429)


# --- the real answers of the setting route ----------------------------------------------- #


def setting_answer(
    client: APIClient, method: str, status: int, body: Any = None
) -> Any:
    """The body of a real answer, after its comparison with the contract."""
    if method == "GET":
        response = client.get(SETTING)
    else:
        response = client.put(SETTING, body, format="json")
    assert response.status_code == status, response.content
    assert_matches_contract(CONTRACT, method, SETTING, status, response.json())
    return response.json()


def _as(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_the_real_settings_match_the_contract(db: None):
    client = _as(person())
    assert setting_answer(client, "GET", 200) == {"window_days": None}
    for days in (0, 366, 7):
        chosen = {"window_days": days}
        assert setting_answer(client, "PUT", 200, chosen) == chosen
        assert setting_answer(client, "GET", 200) == chosen


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_the_real_refusals_of_the_setting_match_the_contract(
    db: None, monkeypatch: pytest.MonkeyPatch
):
    chosen = {"window_days": 7}
    for method in ("GET", "PUT"):
        setting_answer(APIClient(), method, 401, chosen)
    owner = person()
    browser = APIClient(enforce_csrf_checks=True)
    assert browser.login(email=owner.email, password="invented-pass-9")
    setting_answer(browser, "PUT", 403, chosen)
    client = _as(owner)
    setting_answer(client, "PUT", 400, {"window_days": 367})
    setting_answer(client, "PUT", 400, [])
    assert setting_answer(client, "GET", 200) == {"window_days": None}
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "planner": "1/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    for method in ("GET", "PUT"):
        setting_answer(client, method, 429, chosen)

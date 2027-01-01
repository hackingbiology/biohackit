# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M05 contract, part 1: the plan and its setting (openspec/contracts/m05/api.json).

Written before the routes (b5). Its closed lists and its keys are compared with the engine
in backend/planning/, and the two invented answers in fixtures/m05/ with the contract.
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

from accounts.models import Sex
from core.models import GetbasedFlag
from planning import due, inputs, panel
from protocols.facets import PHASES
from terminology.models import ReviewVerdict, RowOrigin
from tests.contracts import check, load_contract, response_drifts

CONTRACT = load_contract(check.DEFAULT_ROOT / "m05" / "api.json")
SCHEMAS = CONTRACT["components"]["schemas"]
EXAMPLES = Path(__file__).parent / "fixtures" / "m05"
PLAN = "/api/planner/plan/"
SETTING = "/api/planner/setting/"
# Every path of the contract waits for its route (b5), which moves it out of here.
PENDING = {PLAN: {"get"}, SETTING: {"get", "put"}}
STATUSES = {
    (PLAN, "get"): {"200", "400", "401", "429"},
    (SETTING, "get"): {"200", "401", "429"},
    (SETTING, "put"): {"200", "400", "401", "403", "429"},
}
GAP_CODES = (*panel.GAPS, due.UNDATED_RESULT, due.UNCONFIRMED_RESULT)
# Design 2 names the kinds of preparation and design 6.6 the types; no code on main does.
KINDS = ("fasting", "not_fasting", "time_window", "washout", "instruction")
TYPES = ("safety", "efficacy", "baseline", "optional")
CLOSED_LISTS: dict[str, tuple[str, ...]] = {
    "GapCode": GAP_CODES,
    "ReasonCode": panel.REASONS,
    "ReasonType": TYPES,
    "Status": due.STATUSES,
    "Phase": PHASES,
    "RequirementKind": KINDS,
    "Origin": tuple(RowOrigin.values),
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


def test_the_paths_are_pending_until_their_routes_exist():
    described = {
        path: set(operations) & check.METHODS
        for path, operations in CONTRACT["paths"].items()
    }
    assert described == PENDING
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

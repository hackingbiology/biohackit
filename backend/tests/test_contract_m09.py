# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M09 contract, written before the code (m09 s2): openspec/contracts/m09/api.json.

The invented examples in fixtures/m09/ are for the pages and the chart until the routes
exist. The tests of each route compare its real answer with the same contract.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from django.urls import Resolver404, resolve
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Profile, User
from dashboards import urls as dashboard_urls
from dashboards.states import RANGE_REASONS
from tests.contracts import assert_matches_contract, check, load_contract

CONTRACT = load_contract(check.DEFAULT_ROOT / "m09" / "api.json")
SCHEMAS = CONTRACT["components"]["schemas"]
EXAMPLES = Path(__file__).parent / "fixtures" / "m09"
MAPPED = {
    "Result": {"x-fhir": "Observation", "x-omop": "MEASUREMENT"},
    "Span": {"x-omop": "DRUG_EXPOSURE"},
}
PREFIX = "/api/dashboard/"
DASHBOARD = PREFIX
# Routes of the dashboard URL file that a later part of M09 will add.
PENDING: dict[str, set[str]] = {
    "/api/dashboard/clocks/": {"get"},
}
SERVED = {
    DASHBOARD,
    "/api/dashboard/biomarkers/{loinc_code}/",
}

pytestmark = pytest.mark.django_db


# scenario: dashboards-and-doctor-view::series-result-is-mapped-view-models-are-not
def test_only_the_result_and_the_span_are_mapped():
    for name, schema in SCHEMAS.items():
        stated = {k: v for k, v in schema.items() if k.startswith("x-")}
        assert stated == MAPPED.get(name, {"x-mapping": "none"}), name


# scenario: dashboards-and-doctor-view::series-result-is-mapped-view-models-are-not
def test_every_loinc_code_and_stored_unit_names_its_system():
    seen = 0
    for name, schema in SCHEMAS.items():
        for key, value in schema["properties"].items():
            if key == "loinc_code":
                assert value["x-code-system"] == "http://loinc.org", name
                seen += 1
            # Units an owner typed (what they take) are text, not a stored code.
            elif key == "unit" and name not in {
                "Span",
                "SheetIntervention",
                "SheetTherapyValue",
            }:
                assert value["x-code-system"] == "http://unitsofmeasure.org", name
                seen += 1
    assert seen > 10


def test_no_answer_can_hold_an_email_a_birth_date_or_a_user_id():
    keys = {key for schema in SCHEMAS.values() for key in schema["properties"]}
    assert not keys & {"email", "date_of_birth", "birth_date", "user", "user_id"}


@pytest.mark.parametrize(
    ("example", "paths"),
    [
        (
            "dashboard",
            ["/api/dashboard/", "/api/public/people/example-person/dashboard/"],
        ),
        (
            "marker",
            [
                "/api/dashboard/biomarkers/0000-A/",
                "/api/public/people/example-person/biomarkers/0000-A/",
            ],
        ),
        (
            "sheet",
            ["/api/doctor-sheets/1/", "/api/public/people/example-person/sheets/1/"],
        ),
    ],
)
def test_the_examples_match_the_contract(example: str, paths: list[str]):
    body: Any = json.loads((EXAMPLES / f"{example}.json").read_text(encoding="utf-8"))
    for path in paths:
        assert_matches_contract(CONTRACT, "get", path, 200, body)


THRESHOLD = {
    "status": "threshold_one_side_only",
    "low": "10",
    "high": None,
    "unit": "unit",
    "source": {
        "name": "Invented source",
        "version": "1",
        "url": "https://example.org/invented",
        "retrieved_at": "2026-01-01",
    },
    "unchecked_side": "high",
}


def _marker_with(slot: str, value: dict[str, Any]) -> Any:
    body: Any = json.loads((EXAMPLES / "marker.json").read_text(encoding="utf-8"))
    body["points"][0]["ranges"][slot] = value
    return body


def _check_marker(body: Any) -> None:
    path = "/api/dashboard/biomarkers/0000-A/"
    assert_matches_contract(CONTRACT, "get", path, 200, body)


def test_the_contract_has_the_codes_of_a_missing_range_and_of_a_one_sided_limit():
    """The routes still answer `no_range`: task a3 computes the ranges."""
    absent = SCHEMAS["RangeAbsent"]["properties"]["reason"]["enum"]
    assert set(absent) == RANGE_REASONS
    for reason in absent:
        _check_marker(_marker_with("laboratory", {"status": "none", "reason": reason}))
    for status in ("threshold_one_side_only", "below", "above", "not_comparable"):
        _check_marker(_marker_with("safety", {**THRESHOLD, "status": status}))


def test_only_a_safety_threshold_has_an_unchecked_side_and_it_always_says_it():
    silent = {k: v for k, v in THRESHOLD.items() if k != "unchecked_side"}
    for slot, value in (("laboratory", THRESHOLD), ("safety", silent)):
        with pytest.raises(AssertionError, match="drifts from the contract"):
            _check_marker(_marker_with(slot, value))


# --- routes and the empty dashboard (M09 a1) -----------------------------------------


def _contract_path(route: str) -> str:
    return PREFIX + re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", route)


def _concrete(path: str) -> str:
    return re.sub(r"\{\w+\}", "1", path)


def _methods(view_class: type) -> set[str]:
    allowed: list[str] = view_class().allowed_methods
    return {name.lower() for name in allowed} - {"options"}


def _resolves(path: str) -> bool:
    try:
        resolve(_concrete(path))
    except Resolver404:
        return False
    return True


def _routed() -> dict[str, set[str]]:
    """Path template and methods of each route of backend/dashboards/urls.py."""
    routed: dict[str, set[str]] = {}
    for pattern in dashboard_urls.urlpatterns:
        path = _contract_path(str(pattern.pattern))
        view_class = pattern.callback.view_class
        assert resolve(_concrete(path)).func.view_class is view_class
        routed[path] = _methods(view_class)
    return routed


def route_differences(contract: dict[str, Any]) -> list[str]:
    """What differs between backend/dashboards/urls.py and the dashboard contract paths."""
    routed = _routed()
    described = {
        path: set(operations) & check.METHODS
        for path, operations in contract["paths"].items()
        if path.startswith(PREFIX)
    }
    differences: list[str] = []
    for path in sorted(described):
        if path in PENDING:
            if path in routed:
                differences.append(
                    f"{path}: in the contract and still listed as pending"
                )
            continue
        if not _resolves(path):
            differences.append(f"{path}: the contract path does not resolve to a route")
    for path in sorted(PENDING):
        if path not in described:
            differences.append(f"{path}: listed as pending but not in the contract")
    for path in sorted(set(routed) - set(described)):
        differences.append(f"{path}: the route is not in the contract")
    for path in sorted(set(routed) & set(described)):
        served = routed[path]
        for method in sorted(served - described[path]):
            differences.append(f"{method.upper()} {path}: not in the contract")
        for method in sorted(described[path] - served):
            differences.append(f"{method.upper()} {path}: not served by the route")
    return differences


def test_every_dashboard_route_is_in_the_contract_or_pending():
    assert route_differences(CONTRACT) == []
    scoped = {path for path in CONTRACT["paths"] if path.startswith(PREFIX)}
    assert scoped == {*SERVED, *PENDING}
    assert len(dashboard_urls.urlpatterns) == len(SERVED)
    assert set(_routed()) == SERVED


def make_user(email: str = "owner@example.com", name: str = "owner-person") -> User:
    user: User = User.objects.create_user(email=email, password=None)
    Profile.objects.create(user=user, display_name=name)
    return user


def signed_in(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def dashboard_answer(response: Any, status: int) -> Any:
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, "GET", DASHBOARD, status, body)
    return body


def test_the_empty_dashboard_matches_the_contract():
    body = dashboard_answer(signed_in(make_user()).get(DASHBOARD), 200)
    assert body["person"] == "owner-person"
    assert body["headline"] == {
        "kind": "coverage",
        "age_delta": None,
        "coverage": {
            "groups_with_results": 0,
            "groups": 0,
            "newest": None,
            "newest_days": None,
        },
        "reason": "no_clock_reading",
        "missing": [],
    }
    assert body["actions"] == [
        {"code": "add_lab_report", "count": None},
        {"code": "import_csv", "count": None},
        {"code": "describe_protocol", "count": None},
        {"code": "prepare_for_doctor", "count": None},
    ]
    assert body["groups_status"] == "not_determinable"
    assert body["groups_reason"] == "no_groups_defined"
    assert body["protocols"] == []
    assert body["groups"] == []
    assert body["clocks"] == []


def test_the_dashboard_needs_sign_in():
    body = dashboard_answer(APIClient().get(DASHBOARD), 401)
    assert set(body) == {"detail"}


def test_the_dashboard_is_rate_limited_per_user(monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"dashboard": "1/min"})
    owner = make_user()
    other = make_user(email="other@example.com", name="other-person")
    owner_client = signed_in(owner)
    assert (
        dashboard_answer(owner_client.get(DASHBOARD), 200)["person"] == "owner-person"
    )
    limited = owner_client.get(DASHBOARD)
    assert dashboard_answer(limited, 429)
    assert limited["Retry-After"].isdigit()
    assert (
        dashboard_answer(signed_in(other).get(DASHBOARD), 200)["person"]
        == "other-person"
    )

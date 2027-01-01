# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M01 terminology contract (x05 d02 part 2): openspec/contracts/m01/api.json.

Both routes of backend/terminology/urls.py are called through the Django test client
and the real response is checked against the contract, for each status the contract
lists. All rows are hand-written synthetic fixtures (99999-x codes, invented names):
no LOINC content and no reference data.
"""

from __future__ import annotations

import copy
import re
import subprocess
import sys
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from django.urls import Resolver404, resolve
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from core.fhir import LOINC_SYSTEM, UCUM_SYSTEM
from core.models import Biomarker, BiomarkerRole
from terminology import urls as terminology_urls
from terminology.models import (
    LoincTerm,
    OptimalRange,
    ReferenceRange,
    SafetyThreshold,
    Source,
    Unit,
)
from tests.contracts import (
    CHECK_SCRIPT,
    assert_matches_contract,
    check,
    load_contract,
)
from tests.reviewed import in_use

CONTRACT_PATH = check.DEFAULT_ROOT / "m01" / "api.json"
CONTRACT = load_contract(CONTRACT_PATH)
PREFIX = "/api/terminology/"
LOINC = "/api/terminology/loinc/"
RANGES_TEMPLATE = "/api/terminology/biomarkers/{loinc_code}/ranges/"
RANGES = "/api/terminology/biomarkers/TEST-1/ranges/"
UNKNOWN_RANGES = "/api/terminology/biomarkers/NOPE/ranges/"
PW = "correct-horse-battery-9"

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def source() -> Source:
    made: Source = Source.objects.create(
        name="contract test fixture",
        version="SYNTHETIC-1",
        licence="test only",
        url="https://example.org/contract-fixture",
        retrieved_at=date(2026, 12, 13),
    )
    return made


@pytest.fixture
def term(source: Source) -> LoincTerm:
    made: LoincTerm = LoincTerm.objects.create(
        loinc_num="99999-1",
        long_common_name="Synthetic zorblax contract analyte",
        short_name="Syn Zor",
        component="Zorblax",
        system="Synthetic specimen",
        property="SynProp",
        scale_type="SynScale",
        status="SYNTHETIC",
        source=source,
    )
    return made


@pytest.fixture
def unit(source: Source) -> Unit:
    made: Unit = Unit.objects.create(ucum_code="mg/L", display="mg/L", source=source)
    return made


@pytest.fixture
def biomarker(unit: Unit, source: Source) -> Biomarker:
    made: Biomarker = Biomarker.objects.create(
        name="synthetic contract analyte",
        loinc_code="TEST-1",
        role=BiomarkerRole.SAFETY,
        unit=unit,
        source=source,
    )
    return made


@pytest.fixture
def client() -> APIClient:
    user = User.objects.create_user(email="m01@example.com", password=PW)
    api = APIClient()
    api.force_authenticate(user)
    return api


def matches(method: str, path: str, response: Response, status: int) -> Any:
    """Assert the status and the contract; return the decoded body."""
    assert response.status_code == status, response.content
    body = response.json()
    assert_matches_contract(CONTRACT, method, path, status, body)
    return body


def add_range(
    model: type,
    biomarker: Biomarker,
    low: str | None,
    high: str | None,
    **strata: str,
):
    """A synthetic range row; the bounds are test numbers, not reference data."""
    return in_use(
        model,
        biomarker=biomarker,
        unit=biomarker.unit,
        source=biomarker.source,
        low=None if low is None else Decimal(low),
        high=None if high is None else Decimal(high),
        **strata,
    )


def add_optimal(biomarker: Biomarker) -> OptimalRange:
    made: OptimalRange = in_use(
        OptimalRange,
        biomarker=biomarker,
        unit=biomarker.unit,
        source=biomarker.source,
        low=Decimal("14"),
        high=Decimal("16"),
        population="synthetic population",
        endpoint="synthetic endpoint",
        evidence_grade="synthetic grade",
        last_reviewed=date(2026, 1, 1),
    )
    return made


# --- the contract file --------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_contract_check_passes_on_the_m01_contract():
    done = subprocess.run(
        [sys.executable, str(CHECK_SCRIPT), str(CONTRACT_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout
    assert done.stdout == "contract check: 1 contract(s), 0 problem(s)\n"
    files, problems = check.discover(check.DEFAULT_ROOT)
    assert CONTRACT_PATH in files
    assert problems == []


def _schema_nodes(node: Any, pointer: str = "") -> list[tuple[str, dict[str, Any]]]:
    """Every JSON object of the contract, with its pointer."""
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(node, dict):
        found.append((pointer, node))
        for key, child in node.items():
            found.extend(_schema_nodes(child, f"{pointer}/{key}"))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            found.extend(_schema_nodes(child, f"{pointer}/{index}"))
    return found


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_code_systems_are_the_two_the_repository_states():
    """LOINC and UCUM, with the URIs of backend/core/fhir.py; no other system."""
    coded = {
        pointer.rsplit("/", 1)[1]: node["x-code-system"]
        for pointer, node in _schema_nodes(CONTRACT)
        if node.get("x-coded") is True
    }
    assert coded == {
        "loinc_num": LOINC_SYSTEM,
        "loinc_code": LOINC_SYSTEM,
        "unit": UCUM_SYSTEM,
        # the path parameter {loinc_code}: its schema sits under the key `schema`
        "schema": LOINC_SYSTEM,
    }
    units = [
        pointer
        for pointer, node in _schema_nodes(CONTRACT["components"]["schemas"])
        if pointer.endswith("/properties/unit")
        and node.get("x-code-system") == UCUM_SYSTEM
    ]
    assert len(units) == 4  # Biomarker and the three kinds of range


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_only_the_loinc_term_states_a_mapping():
    """The one mapping the repository states (terminology/models.py, LoincTerm
    docstring: OMOP CONCEPT); every other schema says x-mapping: none."""
    assert "OMOP CONCEPT mapping: concept_code = loinc_num" in (LoincTerm.__doc__ or "")
    schemas = CONTRACT["components"]["schemas"]
    mapped = {name for name, s in schemas.items() if "x-omop" in s or "x-fhir" in s}
    assert mapped == {"LoincTerm"}
    assert schemas["LoincTerm"]["x-omop"] == "CONCEPT"
    assert "x-fhir" not in schemas["LoincTerm"]
    assert all(s["x-mapping"] == "none" for n, s in schemas.items() if n not in mapped)


def _contract_path(route: str) -> str:
    return PREFIX + re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", route)


def _methods(view_class: type) -> set[str]:
    allowed: list[str] = view_class().allowed_methods
    return {name.lower() for name in allowed} - {"options"}


def _resolves(path: str) -> bool:
    try:
        resolve(re.sub(r"\{\w+\}", "x", path))
    except Resolver404:
        return False
    return True


def route_differences(contract: dict[str, Any]) -> list[str]:
    """What differs between backend/terminology/urls.py and the contract's paths."""
    routed: dict[str, set[str]] = {}
    for pattern in terminology_urls.urlpatterns:
        path = _contract_path(str(pattern.pattern))
        view_class = pattern.callback.view_class
        # The route is really served under /api/terminology/ by this view.
        assert resolve(re.sub(r"\{\w+\}", "x", path)).func.view_class is view_class
        routed[path] = _methods(view_class)
    described = {
        path: set(item) & check.METHODS for path, item in contract["paths"].items()
    }
    differences = [
        f"{path}: the contract path does not resolve to a route"
        for path in sorted(described)
        if not _resolves(path)
    ]
    for path in sorted(set(routed) | set(described)):
        for method in sorted(routed.get(path, set()) - described.get(path, set())):
            differences.append(f"{method.upper()} {path}: not in the contract")
        for method in sorted(described.get(path, set()) - routed.get(path, set())):
            differences.append(f"{method.upper()} {path}: not served by the route")
    return differences


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_every_terminology_route_and_method_is_in_the_contract():
    assert route_differences(CONTRACT) == []
    assert set(CONTRACT["paths"]) == {LOINC, RANGES_TEMPLATE}
    assert len(terminology_urls.urlpatterns) == 2


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_route_comparison_names_a_missing_route_a_missing_method_and_a_dead_path():
    no_route = copy.deepcopy(CONTRACT)
    del no_route["paths"][RANGES_TEMPLATE]
    assert route_differences(no_route) == [
        f"GET {RANGES_TEMPLATE}: not in the contract"
    ]

    no_method = copy.deepcopy(CONTRACT)
    no_method["paths"][LOINC]["post"] = no_method["paths"][LOINC].pop("get")
    assert route_differences(no_method) == [
        f"GET {LOINC}: not in the contract",
        f"POST {LOINC}: not served by the route",
    ]

    dead = copy.deepcopy(CONTRACT)
    dead["paths"]["/api/terminology/units/"] = dead["paths"][LOINC]
    assert route_differences(dead) == [
        "/api/terminology/units/: the contract path does not resolve to a route",
        "GET /api/terminology/units/: not served by the route",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_response_property_names_the_endpoint_and_the_property(
    client, biomarker
):
    add_range(ReferenceRange, biomarker, "10", "20")
    drifted = copy.deepcopy(CONTRACT)
    reference = drifted["components"]["schemas"]["ReferenceRange"]
    del reference["properties"]["method"]
    reference["required"].remove("method")
    response = client.get(RANGES)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", RANGES, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {RANGES} -> 200: response drifts from the contract:",
        "  $.reference[0].method: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_changed_property_type_names_the_endpoint_and_the_property(client, term):
    """A contract that declared decimals or counts differently fails on the real body."""
    drifted = copy.deepcopy(CONTRACT)
    drifted["components"]["schemas"]["LoincPage"]["properties"]["count"] = {
        "type": "string"
    }
    response = client.get(LOINC, {"q": "zorblax"})
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", LOINC, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {LOINC} -> 200: response drifts from the contract:",
        "  $.count: expected string, got integer",
    ]


# --- GET /api/terminology/loinc/ ----------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_loinc_search_follows_the_contract(client, term):
    found = matches("GET", LOINC, client.get(LOINC, {"q": "zorblax"}), 200)
    assert found["count"] == 1
    assert (found["next"], found["previous"]) == (None, None)
    assert found["results"][0]["loinc_num"] == "99999-1"
    assert found["results"][0]["source"]["retrieved_at"] == "2026-12-13"
    by_code = matches("GET", LOINC, client.get(LOINC, {"q": " 99999-1 "}), 200)
    assert by_code["results"][0]["loinc_num"] == "99999-1"
    nothing = matches("GET", LOINC, client.get(LOINC, {"q": "qqqqxxxx"}), 200)
    assert nothing == {"count": 0, "next": None, "previous": None, "results": []}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_loinc_search_with_blank_columns_follows_the_contract(client, source):
    LoincTerm.objects.create(
        loinc_num="99999-2", long_common_name="Synthetic bare zorblax", source=source
    )
    found = matches("GET", LOINC, client.get(LOINC, {"q": "zorblax"}), 200)
    bare = found["results"][0]
    assert (bare["short_name"], bare["system"], bare["status"]) == ("", "", "")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_loinc_search_pages_follow_the_contract(client, source):
    LoincTerm.objects.bulk_create(
        LoincTerm(
            loinc_num=f"99998-{i}",
            long_common_name="Synthetic paged zorblax",
            source=source,
        )
        for i in range(21)
    )
    first = matches("GET", LOINC, client.get(LOINC, {"q": "paged"}), 200)
    assert first["count"] == 21 and len(first["results"]) == 20
    assert first["previous"] is None and "page=2" in first["next"]
    second = matches("GET", LOINC, client.get(LOINC, {"q": "paged", "page": 2}), 200)
    assert len(second["results"]) == 1
    assert second["next"] is None and second["previous"].startswith("http")
    last = matches("GET", LOINC, client.get(LOINC, {"q": "paged", "page": "last"}), 200)
    assert last == second
    small = {"q": "paged", "page_size": 5}
    assert len(matches("GET", LOINC, client.get(LOINC, small), 200)["results"]) == 5
    odd = {"q": "paged", "page_size": "x"}
    assert len(matches("GET", LOINC, client.get(LOINC, odd), 200)["results"]) == 20


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "   "}, {"q": "a" * 201}])
def test_refused_search_text_follows_the_contract(client, term, params):
    refused = matches("GET", LOINC, client.get(LOINC, params), 400)
    assert set(refused) == {"q"}


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("page", ["2", "0", "-1", "abc"])
def test_page_that_does_not_exist_follows_the_contract(client, term, page):
    missing = client.get(LOINC, {"q": "zorblax", "page": page})
    assert matches("GET", LOINC, missing, 404) == {"detail": "Invalid page."}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_throttled_search_follows_the_contract(client, term, monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"loinc_search": "1/min"})
    matches("GET", LOINC, client.get(LOINC, {"q": "zorblax"}), 200)
    throttled = client.get(LOINC, {"q": "zorblax"})
    assert set(matches("GET", LOINC, throttled, 429)) == {"detail"}
    assert throttled["Retry-After"].isdigit()
    # The limit is checked before the search text: a refused search is throttled too.
    matches("GET", LOINC, client.get(LOINC), 429)


# --- GET /api/terminology/biomarkers/{loinc_code}/ranges/ ---------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ranges_without_rows_follow_the_contract(client, biomarker):
    body = matches("GET", RANGES, client.get(RANGES), 200)
    assert body == {
        "biomarker": {
            "loinc_code": "TEST-1",
            "name": "synthetic contract analyte",
            "unit": "mg/L",
        },
        "reference": [],
        "optimal": None,
        "safety": [],
        "value": None,
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ranges_of_every_kind_follow_the_contract(client, biomarker):
    add_range(ReferenceRange, biomarker, "10", "20")
    add_range(ReferenceRange, biomarker, None, "30", lab="Lab A")
    add_range(SafetyThreshold, biomarker, "1", None)
    add_optimal(biomarker)
    plain = matches("GET", RANGES, client.get(RANGES), 200)
    assert plain["value"] is None
    assert plain["reference"][0]["low"] == "10.000000"  # a decimal stays text
    assert plain["reference"][1]["low"] is None
    assert plain["safety"][0]["high"] is None
    assert plain["optimal"]["last_reviewed"] == "2026-01-01"
    statuses = [plain["optimal"]["status"], plain["safety"][0]["status"]]
    assert statuses == [None, None]
    valued = matches("GET", RANGES, client.get(RANGES, {"value": "18"}), 200)
    assert valued["value"] == "18"
    assert [r["status"] for r in valued["reference"]] == ["within", "within"]
    assert valued["optimal"]["status"] == "above"
    assert valued["safety"][0]["status"] == "threshold_one_side_only"
    low = matches("GET", RANGES, client.get(RANGES, {"value": "0.5"}), 200)
    assert low["reference"][0]["status"] == "below"
    assert low["safety"][0]["status"] == "below"
    sides = [body["safety"][0]["unchecked_side"] for body in (plain, valued, low)]
    assert sides == ["high", "high", "high"]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_a_threshold_with_both_bounds_follows_the_contract(client, biomarker):
    add_range(SafetyThreshold, biomarker, "1", "50")
    for value, status in (("0", "below"), ("1", "within"), ("51", "above")):
        body = matches("GET", RANGES, client.get(RANGES, {"value": value}), 200)
        row = body["safety"][0]
        assert (row["status"], row["unchecked_side"]) == (status, None)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_optimal_range_with_incomplete_provenance_follows_the_contract(
    client, biomarker
):
    row = add_optimal(biomarker)
    OptimalRange.objects.filter(pk=row.pk).update(endpoint=None)
    assert matches("GET", RANGES, client.get(RANGES), 200)["optimal"] is None


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("given", "returned"), [("1e3", "1E+3"), (" 7.50 ", "7.50"), ("-0", "-0")]
)
def test_value_is_returned_as_text(client, biomarker, given, returned):
    body = matches("GET", RANGES, client.get(RANGES, {"value": given}), 200)
    assert body["value"] == returned


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("value", ["abc", "NaN", "sNaN", "Infinity", "-Infinity", ""])
def test_refused_value_follows_the_contract(client, biomarker, value):
    refused = matches("GET", RANGES, client.get(RANGES, {"value": value}), 400)
    assert set(refused) == {"value"}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_unknown_analyte_follows_the_contract(client, biomarker):
    matches("GET", UNKNOWN_RANGES, client.get(UNKNOWN_RANGES), 404)
    # The analyte is looked up before the value is read.
    matches("GET", UNKNOWN_RANGES, client.get(UNKNOWN_RANGES, {"value": "abc"}), 404)


# --- both routes: sign-in -----------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("path", [LOINC + "?q=zorblax", RANGES])
def test_request_without_valid_credentials_follows_the_contract(term, biomarker, path):
    anonymous = APIClient()
    assert set(matches("GET", path, anonymous.get(path), 401)) == {"detail"}
    anonymous.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    refused = matches("GET", path, anonymous.get(path), 401)
    assert set(refused) == {"detail", "code", "messages"}


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("path", [LOINC + "?q=zorblax", RANGES])
def test_browser_session_read_follows_the_contract(term, biomarker, path):
    """A GET signed in by session needs no CSRF token, so there is no 403 to list."""
    user = User.objects.create_user(email="session@example.com", password=PW)
    browser = APIClient(enforce_csrf_checks=True)
    assert browser.login(email=user.email, password=PW)
    matches("GET", path, browser.get(path), 200)


# --- known defect, not in the contract ----------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("path", "template", "elsewhere"),
    [
        (LOINC + "?q=a%00b", LOINC, 200),
        ("/api/terminology/biomarkers/a%00b/ranges/", RANGES_TEMPLATE, 404),
    ],
)
def test_known_defect_nul_character_is_a_500_the_contract_does_not_list(
    biomarker, path, template, elsewhere
):
    """Q1625: on PostgreSQL a NUL character in `q` or in the code reaches the database
    driver, which refuses it, and the views do not handle that: a 500 with an HTML
    body. The contract lists no 500 on purpose. When the endpoints answer 400 or 404
    on PostgreSQL too, this test fails: move the case to the contract tests above."""
    user = User.objects.create_user(email="nul@example.com", password=PW)
    api = APIClient(raise_request_exception=False)
    api.force_authenticate(user)
    response = api.get(path)
    assert "500" not in CONTRACT["paths"][template]["get"]["responses"]
    if connection.vendor == "postgresql":
        assert response.status_code == 500
    else:
        matches("GET", path, response, elsewhere)


# --- the statuses -------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the `matches(...)` calls above, and its call are updated."""
    listed = {
        (method.upper(), path, int(status))
        for path, item in CONTRACT["paths"].items()
        for method, operation in item.items()
        if method in check.METHODS
        for status in operation["responses"]
    }
    assert listed == CALLED


CALLED = {
    ("GET", LOINC, 200),
    ("GET", LOINC, 400),
    ("GET", LOINC, 401),
    ("GET", LOINC, 404),
    ("GET", LOINC, 429),
    ("GET", RANGES_TEMPLATE, 200),
    ("GET", RANGES_TEMPLATE, 400),
    ("GET", RANGES_TEMPLATE, 401),
    ("GET", RANGES_TEMPLATE, 404),
}

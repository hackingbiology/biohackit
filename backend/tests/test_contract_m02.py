# SPDX-License-Identifier: AGPL-3.0-or-later
"""The M02 labs contract, part 3a (x05 d02): openspec/contracts/m02/api.json.

The seven lab report routes of backend/core/urls.py are called through the Django test
client and the real response is checked against the contract, for each status the
contract lists. The three result routes and the four import routes are part 3b: they
sit in PENDING_PART_3B, and a route that is in neither place fails here.
All rows are hand-written synthetic fixtures (codes "T-...", units "u1".."u3", invented
names and numbers): no LOINC content and no reference data. The units of the PhenoAge
test are the spellings the code itself asks for (core.phenoage_binding.S2_UNITS).
"""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.urls import Resolver404, resolve
from rest_framework.test import APIClient

from accounts.models import User
from core import phenoage, phenoage_binding
from core import urls as core_urls
from core.fhir import LOINC_SYSTEM, REPORT_LABEL, UCUM_SYSTEM
from core.models import (
    Biomarker,
    BiomarkerRole,
    CalculatedRatioDefinition,
    GetbasedFlag,
    LabReport,
    LabReportImportSource,
    LabReportOrigin,
    LabResult,
    LabResultGetbasedProvenance,
    LabResultValidation,
    OrganSystemPanel,
)
from core.omop import MEASUREMENT_COLUMNS, OMOP_CDM_VERSION
from terminology.models import ReferenceRange, Source, Unit, UnitConversion
from tests.contracts import (
    CHECK_SCRIPT,
    JSON_MEDIA,
    assert_matches_contract,
    check,
    load_contract,
)

CONTRACT_PATH = check.DEFAULT_ROOT / "m02" / "api.json"
CONTRACT = load_contract(CONTRACT_PATH)
REPO = CHECK_SCRIPT.parents[2]
PREFIX = "/api/labs/"
COMPLETENESS = "/api/labs/completeness/"
REPORTS = "/api/labs/reports/"
DETAIL = "/api/labs/reports/{pk}/"
FHIR = "/api/labs/reports/{pk}/fhir/"
OMOP = "/api/labs/reports/{pk}/omop/"
CALCULATED = "/api/labs/reports/{pk}/calculated/"
PHENOAGE = "/api/labs/reports/{pk}/phenoage/"
FHIR_MEDIA = "application/fhir+json"
FHIR_DOC = "docs/fhir/lab-report-mapping.md"
OMOP_DOC = "docs/omop/measurement-mapping.md"
PW = "correct-horse-battery-9"
ABSENT = 999_999  # no report has this id

# Part 3b of d02: routes of backend/core/urls.py the contract does not describe yet.
PENDING_PART_3B = {
    "/api/labs/results/{pk}/convert/",
    "/api/labs/results/{pk}/ranges/",
    "/api/labs/results/{pk}/validation/",
    "/api/labs/imports/csv/preview/",
    "/api/labs/imports/csv/confirm/",
    "/api/labs/imports/getbased/preview/",
    "/api/labs/imports/getbased/confirm/",
}

pytestmark = pytest.mark.django_db


def _fhir_as_plain_json(contract: dict[str, Any]) -> dict[str, Any]:
    """A copy of the contract whose FHIR 200 schema sits under application/json.

    The helper reads only application/json (Q1698). The contract tells the real
    content type; the test checks that header itself and validates the body here.
    """
    plain = copy.deepcopy(contract)
    content = plain["paths"][FHIR]["get"]["responses"]["200"]["content"]
    content[JSON_MEDIA] = content.pop(FHIR_MEDIA)
    return plain


FHIR_AS_JSON = _fhir_as_plain_json(CONTRACT)


def url(template: str, pk: int) -> str:
    return template.format(pk=pk)


def matches(method: str, path: str, response: Any, status: int) -> Any:
    """Assert the status and the contract; return the decoded body (None for 204)."""
    assert response.status_code == status, response.content
    if status == 204:
        assert response.content == b""
        body = None
    else:
        assert response["Content-Type"] == JSON_MEDIA
        body = response.json()
    assert_matches_contract(CONTRACT, method, path, status, body)
    return body


def fhir_matches(path: str, response: Any) -> Any:
    """The FHIR export: its own content type, and the body against the contract."""
    assert response.status_code == 200, response.content
    assert response["Content-Type"] == FHIR_MEDIA
    body = response.json()
    assert_matches_contract(FHIR_AS_JSON, "GET", path, 200, body)
    return body


# --- fixtures: synthetic rows only ---------------------------------------------------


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
def units(source: Source) -> dict[str, Unit]:
    return {
        code: Unit.objects.create(ucum_code=code, display=code, source=source)
        for code in ("u1", "u2", "u3")
    }


def make_analyte(code: str, unit: Unit, source: Source) -> Biomarker:
    made: Biomarker = Biomarker.objects.create(
        name=f"synthetic analyte {code}",
        loinc_code=code,
        role=BiomarkerRole.BASELINE,
        unit=unit,
        source=source,
    )
    return made


@pytest.fixture
def num(units: dict[str, Unit], source: Source) -> Biomarker:
    return make_analyte("T-1", units["u1"], source)


@pytest.fixture
def den(units: dict[str, Unit], source: Source) -> Biomarker:
    return make_analyte("T-2", units["u2"], source)


@pytest.fixture
def user() -> User:
    made: User = User.objects.create_user(email="m02@example.com", password=PW)
    return made


@pytest.fixture
def other() -> User:
    made: User = User.objects.create_user(email="other@example.com", password=PW)
    return made


@pytest.fixture
def client(user: User) -> APIClient:
    api = APIClient()
    api.force_authenticate(user)
    return api


@pytest.fixture
def report(user: User) -> LabReport:
    made: LabReport = LabReport.objects.create(
        owner=user, origin=LabReportOrigin.MANUAL
    )
    return made


@pytest.fixture
def others_report(other: User, num: Biomarker) -> LabReport:
    """An import of another user, with one result: the caller must never reach it."""
    made: LabReport = LabReport.objects.create(
        owner=other, origin=LabReportOrigin.IMPORT, import_name="synthetic-other.csv"
    )
    add(made, num, "1", "u1")
    return made


def add(
    report: LabReport, biomarker: Biomarker, value: str, unit: str, **extra: Any
) -> LabResult:
    made: LabResult = LabResult.objects.create(
        report=report,
        biomarker=biomarker,
        reported_value=value,
        reported_unit=unit,
        **extra,
    )
    return made


def item(**changed: Any) -> dict[str, Any]:
    """One result of a POST body; the numbers are test numbers."""
    return {
        "loinc_code": "T-1",
        "reported_value": "5.5",
        "reported_unit": "u1",
        **changed,
    }


def post(api: APIClient, body: Any) -> Any:
    return api.post(REPORTS, body, format="json")


# --- the contract file --------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_contract_check_passes_on_the_m02_contract():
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


def _nodes(node: Any, pointer: str = "") -> list[tuple[str, dict[str, Any]]]:
    """Every JSON object of the contract, with its pointer."""
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(node, dict):
        found.append((pointer, node))
        for key, child in node.items():
            found.extend(_nodes(child, f"{pointer}/{key}"))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            found.extend(_nodes(child, f"{pointer}/{index}"))
    return found


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_code_systems_are_the_two_the_repository_states():
    """LOINC and UCUM, with the URIs of backend/core/fhir.py; no other system. A unit
    kept as the laboratory wrote it is free text and is not marked (Q1697)."""
    coded = {
        (pointer.rsplit("/", 1)[1], node["x-code-system"])
        for pointer, node in _nodes(CONTRACT)
        if node.get("x-coded") is True
    }
    assert coded == {
        ("loinc_code", LOINC_SYSTEM),
        ("measurement_source_value", LOINC_SYSTEM),
        ("code", LOINC_SYSTEM),  # Observation.code.coding.code
        ("code", UCUM_SYSTEM),  # Observation.valueQuantity.code
        ("normalised_unit", UCUM_SYSTEM),
        ("unit_used", UCUM_SYSTEM),
        ("unit", UCUM_SYSTEM),  # the unit PhenoAge asks for
    }
    as_reported = [
        node
        for pointer, node in _nodes(CONTRACT)
        if pointer.endswith(("/properties/reported_unit", "/unit_source_value"))
    ]
    assert len(as_reported) == 4
    assert not any("x-coded" in node for node in as_reported)


MAPPED = {
    "LabResult": ("Observation", "MEASUREMENT"),
    "LabReport": ("DiagnosticReport", None),
    "FhirBundle": ("Bundle", None),
    "FhirBundleEntry": ("Bundle.entry", None),
    "FhirDiagnosticReport": ("DiagnosticReport", None),
    "FhirObservation": ("Observation", None),
    "FhirOrganization": ("Organization", None),
    "OmopMeasurementRow": (None, "MEASUREMENT"),
}


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_mappings_are_the_ones_the_two_mapping_documents_state():
    """A schema carries x-fhir or x-omop only with the mapping document cited in its
    description; every other schema says x-mapping: none (Q1695, Q1696)."""
    schemas = CONTRACT["components"]["schemas"]
    found = {
        name: (schema.get("x-fhir"), schema.get("x-omop"))
        for name, schema in schemas.items()
        if "x-fhir" in schema or "x-omop" in schema
    }
    assert found == MAPPED
    for name, (fhir, omop) in MAPPED.items():
        assert (FHIR_DOC in schemas[name]["description"]) is (fhir is not None), name
        assert (OMOP_DOC in schemas[name]["description"]) is (omop is not None), name
    unmapped = [schema for name, schema in schemas.items() if name not in MAPPED]
    assert all(schema["x-mapping"] == "none" for schema in unmapped)
    fhir_doc = (REPO / FHIR_DOC).read_text(encoding="utf-8")
    assert fhir_doc.startswith("# FHIR export of a stored lab report: element mapping")
    for element in (
        "| Bundle.resourceType, Bundle.type |",
        "| Bundle.entry, entry.fullUrl, entry.resource |",
        "| DiagnosticReport.result | one reference per `LabResult` of the report",
        "| Observation.code (`coding.system`, `coding.code`) |",
        "| Organization.resourceType, Organization.name |",
    ):
        assert element in fhir_doc
    omop_doc = (REPO / OMOP_DOC).read_text(encoding="utf-8")
    assert omop_doc.startswith("# LabResult → OMOP CDM MEASUREMENT mapping")


def _texts(node: Any) -> list[str]:
    """Every description and summary of the contract."""
    return [
        value
        for _, found in _nodes(node)
        for key, value in found.items()
        if key in ("description", "summary") and isinstance(value, str)
    ]


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_every_cited_file_and_line_exists():
    """A `path:line` written in the contract points to a line of that file that is
    not blank. It does not prove what the line says; it stops an invented citation."""
    cited = {
        (path, int(line))
        for text in _texts(CONTRACT)
        for path, line in re.findall(
            r"((?:backend|docs)/[\w/.-]+\.(?:py|md)):(\d+)", text
        )
    }
    assert len(cited) > 40
    for path, line in sorted(cited):
        lines = (REPO / path).read_text(encoding="utf-8").splitlines()
        assert line <= len(lines) and lines[line - 1].strip(), f"{path}:{line}"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_fixed_values_of_the_contract_equal_the_constants_of_the_code():
    """A value added to or removed from a list in the code fails here."""
    schemas = CONTRACT["components"]["schemas"]
    result = schemas["LabResult"]["properties"]
    assert result["validation_state"]["enum"] == LabResultValidation.values
    assert set(result["plausibility"]["properties"]["status"]["enum"]) == {
        "within",
        "outside",
        "not_checked",
    }
    report = schemas["LabReport"]["properties"]
    assert report["origin"]["enum"] == LabReportOrigin.values
    assert report["import_source"]["enum"] == ["", *LabReportImportSource.values]
    flags = schemas["GetbasedProvenance"]["properties"]["flag"]["enum"]
    assert flags == GetbasedFlag.values
    refusal = schemas["PhenoAgeRefused"]["properties"]["refusal"]["properties"]
    assert refusal["reason"]["enum"] == [
        phenoage_binding.REASON_NOT_MAPPED,
        phenoage_binding.REASON_AMBIGUOUS,
        phenoage_binding.REASON_UNIT_NOT_CONVERTIBLE,
        phenoage.REASON_MISSING,
        phenoage.REASON_NOT_FINITE,
        phenoage.REASON_CRP_NOT_POSITIVE,
        phenoage.REASON_MORTALITY_OUT_OF_RANGE,
    ]
    row = schemas["OmopMeasurementRow"]
    assert tuple(row["properties"]) == MEASUREMENT_COLUMNS
    assert tuple(row["required"]) == MEASUREMENT_COLUMNS
    export = schemas["OmopExport"]["properties"]
    assert export["omop_cdm_version"]["const"] == OMOP_CDM_VERSION
    observation = schemas["FhirObservation"]["properties"]
    coding = observation["code"]["properties"]["coding"]["items"]["properties"]
    assert coding["system"]["const"] == LOINC_SYSTEM
    with_code = observation["valueQuantity"]["oneOf"][0]["properties"]
    assert with_code["system"]["const"] == UCUM_SYSTEM
    label = schemas["FhirDiagnosticReport"]["properties"]["code"]["properties"]
    assert label["text"]["const"] == REPORT_LABEL


# --- routes: the contract, the part-3b pending list and backend/core/urls.py ---------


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
    """Path template and methods of each route of backend/core/urls.py."""
    routed: dict[str, set[str]] = {}
    for pattern in core_urls.urlpatterns:
        path = _contract_path(str(pattern.pattern))
        view_class = pattern.callback.view_class
        # The route is really served under /api/labs/ by this view.
        assert resolve(_concrete(path)).func.view_class is view_class
        routed[path] = _methods(view_class)
    return routed


def route_differences(contract: dict[str, Any], pending: set[str]) -> list[str]:
    """What differs between backend/core/urls.py and the contract plus the pending list."""
    routed = _routed()
    described = {
        path: set(operations) & check.METHODS
        for path, operations in contract["paths"].items()
    }
    differences = [
        f"{path}: the contract path does not resolve to a route"
        for path in sorted(described)
        if not _resolves(path)
    ]
    differences += [
        f"{path}: the pending path is not a route"
        for path in sorted(pending - set(routed))
    ]
    differences += [
        f"{path}: in the contract and still in the pending list"
        for path in sorted(pending & set(described))
    ]
    for path in sorted(set(routed) - set(described) - pending):
        differences.append(
            f"{path}: neither in the contract nor in the part-3b pending list"
        )
    for path in sorted(described):
        served = routed.get(path, set())
        for method in sorted(served - described[path]):
            differences.append(f"{method.upper()} {path}: not in the contract")
        for method in sorted(described[path] - served):
            differences.append(f"{method.upper()} {path}: not served by the route")
    return differences


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_every_labs_route_is_in_the_contract_or_in_the_pending_list():
    assert route_differences(CONTRACT, PENDING_PART_3B) == []
    assert set(CONTRACT["paths"]) == {
        COMPLETENESS,
        REPORTS,
        DETAIL,
        FHIR,
        OMOP,
        CALCULATED,
        PHENOAGE,
    }
    assert len(core_urls.urlpatterns) == 14
    assert len(CONTRACT["paths"]) + len(PENDING_PART_3B) == 14


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_route_comparison_names_what_differs():
    forgotten = PENDING_PART_3B - {"/api/labs/results/{pk}/ranges/"}
    assert route_differences(CONTRACT, forgotten) == [
        "/api/labs/results/{pk}/ranges/: neither in the contract nor in the part-3b "
        "pending list"
    ]

    no_route = copy.deepcopy(CONTRACT)
    del no_route["paths"][OMOP]
    assert route_differences(no_route, PENDING_PART_3B) == [
        f"{OMOP}: neither in the contract nor in the part-3b pending list"
    ]

    no_method = copy.deepcopy(CONTRACT)
    del no_method["paths"][DETAIL]["delete"]
    no_method["paths"][FHIR]["post"] = no_method["paths"][FHIR]["get"]
    assert route_differences(no_method, PENDING_PART_3B) == [
        f"DELETE {DETAIL}: not in the contract",
        f"POST {FHIR}: not served by the route",
    ]

    dead = copy.deepcopy(CONTRACT)
    dead["paths"]["/api/labs/panels/"] = dead["paths"][COMPLETENESS]
    assert route_differences(dead, PENDING_PART_3B) == [
        "/api/labs/panels/: the contract path does not resolve to a route",
        "GET /api/labs/panels/: not served by the route",
    ]

    stale = PENDING_PART_3B | {OMOP, "/api/labs/imports/pdf/preview/"}
    assert route_differences(CONTRACT, stale) == [
        "/api/labs/imports/pdf/preview/: the pending path is not a route",
        f"{OMOP}: in the contract and still in the pending list",
    ]


# --- drift is named: mutation tests ---------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_removed_response_property_names_the_endpoint_and_the_property(
    client, report, num
):
    add(report, num, "6", "u1")
    drifted = copy.deepcopy(CONTRACT)
    result = drifted["components"]["schemas"]["LabResult"]
    del result["properties"]["device"]
    result["required"].remove("device")
    path = url(DETAIL, report.pk)
    response = client.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", path, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {path} -> 200: response drifts from the contract:",
        "  $.results[0].device: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_changed_property_type_names_the_endpoint_and_the_property(client, report, num):
    """A contract that declared the decimal as a number fails on the real body."""
    add(report, num, "6", "u1")
    drifted = copy.deepcopy(CONTRACT)
    row = drifted["components"]["schemas"]["OmopMeasurementRow"]["properties"]
    row["value_source_value"] = {"type": "number"}
    path = url(OMOP, report.pk)
    response = client.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "GET", path, response.status_code, response.json()
        )
    assert str(caught.value).splitlines() == [
        f"GET {path} -> 200: response drifts from the contract:",
        "  $.rows[0].value_source_value: expected number, got string",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_undeclared_status_names_the_endpoint_and_the_status(client, report):
    """A status the endpoint returns and the contract does not list is a failure."""
    drifted = copy.deepcopy(CONTRACT)
    del drifted["paths"][DETAIL]["delete"]["responses"]["409"]
    path = url(DETAIL, report.pk)
    response = client.delete(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(
            drifted, "DELETE", path, response.status_code, response.json()
        )
    assert str(caught.value) == (
        f"DELETE {path} -> 409: status 409 is not in the contract "
        "(documented: 204, 401, 403, 404)"
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_drift_in_the_fhir_bundle_names_the_endpoint_and_the_property(
    client, report, num
):
    add(report, num, "6", "u1")
    drifted = copy.deepcopy(FHIR_AS_JSON)
    del drifted["components"]["schemas"]["FhirBundle"]["properties"]["type"]
    path = url(FHIR, report.pk)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(drifted, "GET", path, 200, client.get(path).json())
    assert str(caught.value).splitlines() == [
        f"GET {path} -> 200: response drifts from the contract:",
        "  $.type: property is not in the contract",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_helper_reads_only_plain_json_so_the_fhir_schema_is_read_through_a_copy(
    client, report
):
    """Q1698: the export is application/fhir+json and the contract says so. The helper
    refuses that as it is; nothing in the helper or the check is changed for it."""
    responses = CONTRACT["paths"][FHIR]["get"]["responses"]
    assert set(responses["200"]["content"]) == {FHIR_MEDIA}
    path = url(FHIR, report.pk)
    response = client.get(path)
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(CONTRACT, "GET", path, 200, response.json())
    assert str(caught.value) == (
        f"GET {path} -> 200: the contract has no application/json schema for this status"
    )
    fhir_matches(path, response)
    # The copy differs from the contract in that one media type key only.
    back = copy.deepcopy(FHIR_AS_JSON)
    content = back["paths"][FHIR]["get"]["responses"]["200"]["content"]
    content[FHIR_MEDIA] = content.pop(JSON_MEDIA)
    assert back == CONTRACT


# --- GET /api/labs/completeness/ ------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_completeness_without_panels_follows_the_contract(client):
    assert matches("GET", COMPLETENESS, client.get(COMPLETENESS), 200) == {"panels": []}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_completeness_of_a_panel_follows_the_contract(
    client, report, others_report, num, den, source
):
    panel = OrganSystemPanel.objects.create(name="synthetic panel", source=source)
    panel.expected_biomarkers.set([num, den])
    empty = OrganSystemPanel.objects.create(name="synthetic empty panel", source=source)
    add(others_report, den, "1", "u2", collected_at="2026-11-01T08:00:00Z")
    nothing = matches("GET", COMPLETENESS, client.get(COMPLETENESS), 200)
    assert [p["name"] for p in nothing["panels"]] == [empty.name, panel.name]
    assert nothing["panels"][0]["expected_count"] == 0
    assert nothing["panels"][0]["sparse"] is False
    assert nothing["panels"][1]["present"] == []  # another user's results do not count
    assert nothing["panels"][1]["last_collected_at"] is None

    add(report, num, "6", "u1")
    undated = matches("GET", COMPLETENESS, client.get(COMPLETENESS), 200)["panels"][1]
    assert undated["present"] == [{"biomarker_id": num.pk, "loinc_code": "T-1"}]
    assert undated["missing"] == [{"biomarker_id": den.pk, "loinc_code": "T-2"}]
    assert (undated["last_collected_at"], undated["age_days"]) == (None, None)
    assert undated["sparse"] is True

    add(report, den, "4", "zz", reported_at="2026-01-01T08:00:00+00:00")
    dated = matches("GET", COMPLETENESS, client.get(COMPLETENESS), 200)["panels"][1]
    assert dated["present_count"] == 2 and dated["sparse"] is False
    assert dated["last_collected_at"] == "2026-01-01T08:00:00+00:00"
    assert dated["age_days"] > 0
    assert dated["source"] == {
        "name": "contract test fixture",
        "version": "SYNTHETIC-1",
        "url": "https://example.org/contract-fixture",
    }


# --- POST /api/labs/reports/ ----------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_created_report_follows_the_contract(client, num, den, source):
    ReferenceRange.objects.create(
        biomarker=num,
        unit=num.unit,
        source=source,
        low=Decimal("1"),
        high=Decimal("9"),
    )
    body = {
        "laboratory": "Synthetic Lab",
        "ignored": True,
        "results": [
            item(
                method="synthetic method",
                device="synthetic device",
                collected_at="2026-01-01T10:00:00+02:00",
                reported_at="2026-01-02T10:00:00Z",
            ),
            item(loinc_code="T-2", reported_unit="as written", laboratory="Other Lab"),
        ],
    }
    made = matches("POST", REPORTS, post(client, body), 201)
    assert (made["origin"], made["import_name"], made["import_source"]) == (
        "manual",
        "",
        "",
    )
    assert made["original_retained"] is False
    full, bare = made["results"]
    assert full["laboratory"] == "Synthetic Lab"  # taken from the report
    assert full["collected_at"] == "2026-01-01T08:00:00Z"
    assert full["reported_value"] == "5.500000"  # a decimal stays text
    assert (full["normalised_value"], full["normalised_unit"]) == (
        "5.500000000000",
        "u1",
    )
    assert full["plausibility"]["status"] == "within"
    assert full["plausibility"]["range_source"]["id"] == source.pk
    assert full["getbased_provenance"] is None
    assert bare["laboratory"] == "Other Lab"
    assert (bare["method"], bare["device"], bare["collected_at"]) == (None, None, None)
    assert (bare["normalised_value"], bare["normalised_unit"]) == (None, None)
    assert bare["plausibility"] == {"status": "not_checked", "range_source": None}


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_value_outside_the_range_is_stored_and_follows_the_contract(
    client, num, source
):
    ReferenceRange.objects.create(
        biomarker=num, unit=num.unit, source=source, low=None, high=Decimal("2")
    )
    made = matches("POST", REPORTS, post(client, {"results": [item()]}), 201)
    assert made["laboratory"] is None
    assert made["results"][0]["plausibility"]["status"] == "outside"


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("body", "refused"),
    [
        ([1], {"non_field_errors"}),
        ("text", {"non_field_errors"}),
        (None, {"non_field_errors"}),
        ({}, {"results"}),
        ({"results": []}, {"results"}),
        ({"results": {"0": item()}}, {"results"}),
        ({"results": [item()] * 201}, {"results"}),
        ({"results": [item()], "laboratory": 5}, {"laboratory"}),
        ({"results": [item()], "laboratory": "x" * 201}, {"laboratory"}),
        ({"results": [item()], "laboratory": "a\x00b"}, {"laboratory"}),
    ],
)
def test_refused_report_follows_the_contract(client, num, body, refused):
    sent = client.post(REPORTS, json.dumps(body), content_type=JSON_MEDIA)
    answer = matches("POST", REPORTS, sent, 400)
    assert set(answer) == refused
    assert all(isinstance(message, str) for message in answer.values())
    assert LabReport.objects.count() == 0


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("bad", "field"),
    [
        (5, "non_field_errors"),
        (item(loinc_code="nope"), "loinc_code"),
        (item(loinc_code=""), "loinc_code"),
        (item(loinc_code="a\x00b"), "loinc_code"),
        (item(reported_value=2.5), "reported_value"),
        (item(reported_value="abc"), "reported_value"),
        (item(reported_value="NaN"), "reported_value"),
        (item(reported_value="1.1234567"), "reported_value"),
        (item(reported_value="1" * 41), "reported_value"),
        (item(reported_unit=""), "reported_unit"),
        (item(reported_unit="x" * 65), "reported_unit"),
        (item(method=7), "method"),
        (item(device="x" * 201), "device"),
        (item(collected_at="2026-01-01T10:00:00"), "collected_at"),
        (item(reported_at="2026-02-30T10:00:00Z"), "reported_at"),
        (item(reported_at=20260101), "reported_at"),
    ],
)
def test_refused_result_follows_the_contract_and_stores_nothing(
    client, num, bad, field
):
    """The index of the refused result, then its field, then a list of messages."""
    answer = matches("POST", REPORTS, post(client, {"results": [item(), bad]}), 400)
    assert set(answer) == {"results"}
    assert set(answer["results"]) == {"1"}
    assert set(answer["results"]["1"]) == {field}
    assert (LabReport.objects.count(), LabResult.objects.count()) == (0, 0)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_result_refused_by_the_model_follows_the_contract(client, num, source):
    """An analyte that needs a laboratory and a method (Q66) refuses a bare result
    with a message that belongs to no field."""
    Biomarker.objects.filter(pk=num.pk).update(
        category="microbiome", category_source=source
    )
    answer = matches("POST", REPORTS, post(client, {"results": [item()]}), 400)
    assert set(answer["results"]["0"]) == {"non_field_errors"}
    assert LabReport.objects.count() == 0


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_body_that_is_not_json_follows_the_contract(client, num):
    sent = client.post(REPORTS, "{", content_type=JSON_MEDIA)
    assert set(matches("POST", REPORTS, sent, 400)) == {"detail"}


# --- GET and DELETE /api/labs/reports/{pk}/ -------------------------------------------


def make_import(owner: User, num: Biomarker) -> tuple[LabReport, LabResult, LabResult]:
    """A get-based import with two results, written through the ORM."""
    made: LabReport = LabReport.objects.create(
        owner=owner,
        origin=LabReportOrigin.IMPORT,
        import_name="synthetic-archive.json",
        import_source=LabReportImportSource.GETBASED,
        import_format="getbased-export",
        import_format_version=1,
    )
    return made, add(made, num, "6", "u1"), add(made, num, "7", "as written")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_imported_report_with_getbased_provenance_follows_the_contract(
    client, user, num
):
    report, read_by_model, plain = make_import(user, num)
    # The names of a retained original, without writing a file: the endpoint only
    # reports whether one is kept, its hash and its size.
    LabReport.objects.filter(pk=report.pk).update(
        original_file="lab-reports/synthetic.csv",
        original_sha256="0" * 64,
        original_size=12,
    )
    LabResultGetbasedProvenance.objects.create(
        result=read_by_model,
        has_marker_sources=True,
        ms_reported=True,
        ms_file="synthetic.pdf",
        ms_at="2026-01-01 as written",
        ms_snapshot_id="synthetic-snapshot",
        manually_edited=True,
        imported_with_present=True,
        imported_with_model_id=None,
        imported_with_provider="synthetic provider",
        flag=GetbasedFlag.AI_READ,
        entry_date=date(2026, 1, 1),
    )
    LabResultGetbasedProvenance.objects.create(
        result=plain,
        has_marker_sources=False,
        manually_edited=False,
        imported_with_present=False,
        flag=GetbasedFlag.ORIGIN_UNKNOWN,
        entry_date=date(2026, 1, 2),
    )
    path = url(DETAIL, report.pk)
    body = matches("GET", path, client.get(path), 200)
    assert (body["origin"], body["import_source"]) == ("import", "getbased")
    assert (body["import_format"], body["import_format_version"]) == (
        "getbased-export",
        1,
    )
    assert body["original_retained"] is True
    assert (body["original_sha256"], body["original_size"]) == ("0" * 64, 12)
    first, second = (r["getbased_provenance"] for r in body["results"])
    assert first["flag"] == "ai_read" and first["edited_label"] is not None
    assert first["imported_with"]["model_id"] == "unknown"
    assert first["imported_with"]["provider"] == "synthetic provider"
    assert first["marker_sources"]["at"] == "2026-01-01 as written"
    assert first["entry_date"] == "2026-01-01"
    assert second["imported_with"] is None and second["edited_label"] is None
    assert second["marker_sources"] == {
        "reported": None,
        "file": None,
        "at": None,
        "snapshot_id": None,
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_report_without_results_follows_the_contract(client, report):
    path = url(DETAIL, report.pk)
    assert matches("GET", path, client.get(path), 200)["results"] == []


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("state", LabResultValidation.values)
def test_result_in_every_validation_state_follows_the_contract(
    client, report, num, state
):
    add(report, num, "6", "u1", laboratory="L", method="m", validation_state=state)
    path = url(DETAIL, report.pk)
    result = matches("GET", path, client.get(path), 200)["results"][0]
    assert result["validation_state"] == state
    assert result["aggregation_eligible"] is (
        state in ("user_confirmed", "source_verified")
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_rolled_back_import_follows_the_contract(client, user, num):
    report, _, _ = make_import(user, num)
    path = url(DETAIL, report.pk)
    assert matches("DELETE", path, client.delete(path), 204) is None
    assert (LabReport.objects.count(), LabResult.objects.count()) == (0, 0)
    matches("DELETE", path, client.delete(path), 404)
    matches("GET", path, client.get(path), 404)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_typed_report_cannot_be_rolled_back_and_follows_the_contract(
    client, report, num
):
    add(report, num, "6", "u1")
    path = url(DETAIL, report.pk)
    assert set(matches("DELETE", path, client.delete(path), 409)) == {"detail"}
    assert (LabReport.objects.count(), LabResult.objects.count()) == (1, 1)


# --- GET /api/labs/reports/{pk}/fhir/ -------------------------------------------------


def _resources(bundle: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    resources = [entry["resource"] for entry in bundle["entry"]]
    return [r for r in resources if r["resourceType"] == kind]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_fhir_export_follows_the_contract(client, report, num, den):
    add(
        report,
        num,
        "6.5",
        "u1",
        laboratory="Synthetic Lab",
        method="synthetic method",
        collected_at="2026-01-01T10:00:00+02:00",
        reported_at="2026-01-02T10:00:00Z",
    )
    add(report, den, "4", "as written")
    path = url(FHIR, report.pk)
    bundle = fhir_matches(path, client.get(path))
    kinds = [entry["resource"]["resourceType"] for entry in bundle["entry"]]
    assert kinds == ["DiagnosticReport", "Observation", "Observation", "Organization"]
    full, bare = _resources(bundle, "Observation")
    assert full["valueQuantity"] == {"value": 6.5, "system": UCUM_SYSTEM, "code": "u1"}
    assert full["code"]["coding"] == [{"system": LOINC_SYSTEM, "code": "T-1"}]
    assert full["effectiveDateTime"] == "2026-01-01T08:00:00+00:00"
    assert full["method"] == {"text": "synthetic method"}
    assert bare["valueQuantity"] == {"value": 4, "unit": "as written"}
    assert set(bare) == {"resourceType", "status", "code", "valueQuantity"}
    organization = bundle["entry"][3]
    assert full["performer"] == [{"reference": organization["fullUrl"]}]
    assert organization["resource"]["name"] == "Synthetic Lab"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_fhir_export_of_a_report_without_results_follows_the_contract(client, report):
    path = url(FHIR, report.pk)
    bundle = fhir_matches(path, client.get(path))
    assert len(bundle["entry"]) == 1
    assert bundle["entry"][0]["resource"]["result"] == []


# --- GET /api/labs/reports/{pk}/omop/ -------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_omop_export_follows_the_contract(client, report, num, den):
    dated = add(report, num, "6.5", "u1", collected_at="2026-01-01T10:00:00+02:00")
    add(report, den, "4", "as written", reported_at="2026-01-02T10:00:00Z")
    add(report, num, "9", "u1", validation_state=LabResultValidation.RETRACTED)
    path = url(OMOP, report.pk)
    body = matches("GET", path, client.get(path), 200)
    assert body["omop_cdm_version"] == "5.4"
    assert body["columns"] == list(MEASUREMENT_COLUMNS)
    normalised, as_reported = body["rows"]  # the retracted result is not exported
    assert normalised["measurement_id"] == dated.pk
    assert normalised["measurement_date"] == "2026-01-01"
    assert normalised["measurement_datetime"] == "2026-01-01T08:00:00"
    assert normalised["measurement_time"] == "08:00:00"
    assert normalised["value_as_number"] == 6.5  # a JSON number here, not text (Q1699)
    assert normalised["unit_source_value"] == "u1"
    assert normalised["measurement_source_value"] == "T-1"
    assert as_reported["value_as_number"] is None
    assert as_reported["measurement_date"] is None  # reported_at is never used
    assert as_reported["unit_source_value"] == "as written"
    assert as_reported["value_source_value"] == "4.000000"
    filled = {
        column for row in body["rows"] for column in row if row[column] is not None
    }
    assert not any(column.endswith("_id") for column in filled - {"measurement_id"})


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_omop_export_without_rows_follows_the_contract(client, report, num):
    add(report, num, "9", "u1", validation_state=LabResultValidation.RETRACTED)
    path = url(OMOP, report.pk)
    assert matches("GET", path, client.get(path), 200)["rows"] == []


# --- GET /api/labs/reports/{pk}/calculated/ -------------------------------------------


@pytest.fixture
def definition(
    num: Biomarker, den: Biomarker, units: dict[str, Unit], source: Source
) -> CalculatedRatioDefinition:
    made: CalculatedRatioDefinition = CalculatedRatioDefinition.objects.create(
        name="synthetic ratio",
        numerator=num,
        denominator=den,
        numerator_unit=units["u1"],
        denominator_unit=units["u2"],
        source=source,
    )
    return made


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_calculated_without_definitions_follows_the_contract(client, report):
    path = url(CALCULATED, report.pk)
    assert matches("GET", path, client.get(path), 200) == {
        "report_id": report.pk,
        "markers": [],
        "note": "no_definitions_stored",
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_computed_ratio_follows_the_contract(
    client, report, definition, num, den, units, source
):
    UnitConversion.objects.create(
        from_unit=units["u3"], to_unit=units["u2"], factor=Decimal("2"), source=source
    )
    add(report, num, "6", "u1", collected_at="2026-11-01T08:00:00Z")
    add(report, den, "1", "u3", reported_at="2026-11-02T08:00:00Z")
    path = url(CALCULATED, report.pk)
    body = matches("GET", path, client.get(path), 200)
    assert "note" not in body
    (marker,) = body["markers"]
    assert (marker["status"], marker["calculated"]) == ("computed", True)
    assert Decimal(marker["value"]) == Decimal("3")
    numerator, denominator = marker["inputs"]
    assert (numerator["role"], denominator["role"]) == ("numerator", "denominator")
    assert numerator["converted"] is False and numerator["conversion_source"] is None
    assert numerator["collected_at"] == "2026-11-01T08:00:00+00:00"
    assert denominator["converted"] is True
    assert denominator["conversion_source"]["name"] == "contract test fixture"
    assert (denominator["reported_unit"], denominator["unit_used"]) == ("u3", "u2")


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ratio_that_cannot_be_computed_follows_the_contract(
    client, report, definition, num, den
):
    path = url(CALCULATED, report.pk)
    (missing,) = matches("GET", path, client.get(path), 200)["markers"]
    assert (missing["status"], missing["value"]) == ("not_computable", None)
    assert missing["reasons"] == [
        "missing_input:numerator",
        "missing_input:denominator",
    ]
    add(report, num, "6", "u1")
    add(report, num, "7", "u1")
    add(report, den, "4", "as written")
    (unclear,) = matches("GET", path, client.get(path), 200)["markers"]
    assert unclear["reasons"] == [
        "ambiguous_input:numerator",
        "unit_not_convertible:denominator",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_ratio_with_a_zero_denominator_follows_the_contract(
    client, report, definition, num, den
):
    add(report, num, "6", "u1")
    add(report, den, "0", "u2")
    path = url(CALCULATED, report.pk)
    (marker,) = matches("GET", path, client.get(path), 200)["markers"]
    assert marker["reasons"] == ["denominator_zero"]


# --- GET /api/labs/reports/{pk}/phenoage/ ---------------------------------------------

# Test numbers, not reference data; the units are the ones the code asks for.
PHENOAGE_CODES = {field: f"T-P{i}" for i, field in enumerate(phenoage_binding.S2_UNITS)}
PHENOAGE_VALUES = {
    "albumin_g_per_l": "45",
    "creatinine_umol_per_l": "80",
    "glucose_mmol_per_l": "5",
    "crp_mg_per_dl": "0.1",
    "lymphocyte_percent": "30",
    "mcv_fl": "90",
    "rdw_percent": "13",
    "alp_u_per_l": "70",
    "wbc_10e3_per_ul": "6",
}


@pytest.fixture
def phenoage_analytes(source: Source, monkeypatch) -> dict[str, Biomarker]:
    """Nine synthetic analytes, bound to the fields by a patched code map: the real
    map is empty (Q79), so without the patch only one refusal can be observed."""
    monkeypatch.setattr(phenoage_binding, "LOINC_BY_FIELD", PHENOAGE_CODES)
    made = {
        code: Unit.objects.create(ucum_code=code, display=code, source=source)
        for code in sorted(set(phenoage_binding.S2_UNITS.values()))
    }
    return {
        field: make_analyte(PHENOAGE_CODES[field], made[unit], source)
        for field, unit in phenoage_binding.S2_UNITS.items()
    }


def add_phenoage_results(
    report: LabReport, analytes: dict[str, Biomarker], **changed: str
) -> None:
    for field, value in {**PHENOAGE_VALUES, **changed}.items():
        add(report, analytes[field], value, phenoage_binding.S2_UNITS[field])


def phenoage_path(pk: int, query: str = "?age_years=40") -> str:
    return url(PHENOAGE, pk) + query


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_phenoage_as_it_answers_today_follows_the_contract(client, report):
    assert phenoage_binding.LOINC_BY_FIELD == {}
    path = phenoage_path(report.pk)
    assert matches("GET", path, client.get(path), 200) == {
        "refusal": {"reason": "analyte_not_mapped", "field": "albumin_g_per_l"}
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_phenoage_result_follows_the_contract(client, report, phenoage_analytes):
    add_phenoage_results(report, phenoage_analytes)
    path = phenoage_path(report.pk)
    body = matches("GET", path, client.get(path), 200)
    assert isinstance(body["phenoage_years"], float)
    assert [used["field"] for used in body["inputs"]] == list(phenoage_binding.S2_UNITS)
    assert body["inputs"][0] == {
        "field": "albumin_g_per_l",
        "lab_result_id": LabResult.objects.order_by("pk").first().pk,
        "value": 45.0,
        "unit": "g/L",
        "converted": False,
    }
    assert body["constants_version"] == phenoage.CONSTANTS_VERSION


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("changed", "reason", "field"),
    [
        ({"crp_mg_per_dl": "0"}, "crp_not_positive", "crp_mg_per_dl"),
        (
            {"glucose_mmol_per_l": "99999999999999"},
            "mortality_score_out_of_range",
            None,
        ),
    ],
)
def test_phenoage_refused_by_the_engine_follows_the_contract(
    client, report, phenoage_analytes, changed, reason, field
):
    add_phenoage_results(report, phenoage_analytes, **changed)
    path = phenoage_path(report.pk)
    assert matches("GET", path, client.get(path), 200) == {
        "refusal": {"reason": reason, "field": field}
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_phenoage_refused_for_its_inputs_follows_the_contract(
    client, report, phenoage_analytes
):
    path = phenoage_path(report.pk)
    missing = matches("GET", path, client.get(path), 200)
    assert missing["refusal"]["reason"] == "missing_input"
    add(report, phenoage_analytes["albumin_g_per_l"], "4.5", "as written")
    odd_unit = matches("GET", path, client.get(path), 200)
    assert odd_unit["refusal"]["reason"] == "unit_not_convertible"
    add(report, phenoage_analytes["albumin_g_per_l"], "45", "g/L")
    twice = matches("GET", path, client.get(path), 200)
    assert twice["refusal"] == {
        "reason": "ambiguous_analyte",
        "field": "albumin_g_per_l",
    }


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    "query",
    ["", "?age_years=", "?age_years=abc", "?age_years=NaN", "?age_years=1e999"],
)
def test_refused_age_follows_the_contract(client, report, query):
    path = phenoage_path(report.pk, query)
    assert set(matches("GET", path, client.get(path), 400)) == {"age_years"}
    # The report is looked up before the age is read.
    unknown = phenoage_path(ABSENT, query)
    matches("GET", unknown, client.get(unknown), 404)


# --- every route: owner isolation and sign-in ----------------------------------------

BY_ID = [
    ("GET", DETAIL),
    ("DELETE", DETAIL),
    ("GET", FHIR),
    ("GET", OMOP),
    ("GET", CALCULATED),
    ("GET", PHENOAGE),
]
EVERY_OPERATION = [("GET", COMPLETENESS), ("POST", REPORTS), *BY_ID]


def call(api: APIClient, method: str, path: str) -> Any:
    if path.endswith("/phenoage/"):
        path += "?age_years=40"
    if method == "POST":
        return api.post(path, {"results": [item()]}, format="json")
    return api.delete(path) if method == "DELETE" else api.get(path)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), BY_ID)
def test_another_users_report_is_a_404_that_follows_the_contract(
    client, others_report, method, template
):
    """Another user's report and a report that does not exist get the same answer,
    and the DELETE deletes nothing."""
    theirs = url(template, others_report.pk)
    hidden = matches(method, theirs, call(client, method, theirs), 404)
    absent = url(template, ABSENT)
    assert matches(method, absent, call(client, method, absent), 404) == hidden
    assert LabReport.objects.filter(pk=others_report.pk).exists()
    assert LabResult.objects.filter(report=others_report).count() == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(("method", "template"), EVERY_OPERATION)
def test_request_without_valid_credentials_follows_the_contract(
    others_report, method, template
):
    path = url(template, others_report.pk)
    anonymous = APIClient()
    assert set(matches(method, path, call(anonymous, method, path), 401)) == {"detail"}
    anonymous.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    refused = matches(method, path, call(anonymous, method, path), 401)
    assert set(refused) == {"detail", "code", "messages"}
    assert LabReport.objects.count() == 1


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_browser_session_follows_the_contract(user, num):
    """Signed in by session: a write without a CSRF token is a 403 and changes
    nothing; a read needs no token, so the read-only routes list no 403."""
    report, _, _ = make_import(user, num)
    browser = APIClient(enforce_csrf_checks=True)
    assert browser.login(email=user.email, password=PW)
    refused = matches("POST", REPORTS, call(browser, "POST", REPORTS), 403)
    assert set(refused) == {"detail"}
    path = url(DETAIL, report.pk)
    matches("DELETE", path, browser.delete(path), 403)
    assert LabReport.objects.count() == 1
    matches("GET", path, browser.get(path), 200)
    matches("GET", COMPLETENESS, browser.get(COMPLETENESS), 200)
    for template in (OMOP, CALCULATED, PHENOAGE):
        read = url(template, report.pk)
        matches("GET", read, call(browser, "GET", read), 200)
    fhir_matches(url(FHIR, report.pk), browser.get(url(FHIR, report.pk)))


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize("pk", ["abc", "-1", "1.5"])
def test_id_that_is_not_digits_matches_no_route(client, pk):
    """Written in the description of the path parameter: such a path is not one of
    the routes, so the answer is the HTML 404 page of the site, not a contract body."""
    response = client.get(f"/api/labs/reports/{pk}/")
    assert response.status_code == 404
    assert response["Content-Type"].startswith("text/html")


# --- known defects, not in the contract -----------------------------------------------


def _raw_post(user: User, body: dict[str, Any]) -> Any:
    api = APIClient(raise_request_exception=False)
    api.force_authenticate(user)
    return api.post(REPORTS, json.dumps(body), content_type=JSON_MEDIA)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    "body",
    [
        {"results": [item()], "laboratory": "a\ud800b"},
        {"results": [item(loinc_code="a\ud800b")]},
        {"results": [item(reported_unit="a\ud800b")]},
        {"results": [item(method="a\ud800b")]},
        {"results": [item(device="a\ud800b")]},
    ],
)
def test_known_defect_lone_surrogate_is_a_500_the_contract_does_not_list(
    user, num, body
):
    """Q1700: a JSON text with a lone surrogate (written `\\ud800` in the body) reaches
    the database, which cannot encode it, and the view does not handle that: a 500
    with an HTML body, on SQLite and on PostgreSQL. Nothing is stored. The contract
    lists no 500 on purpose. When the endpoint answers 400, this test fails: move the
    cases to the contract tests above."""
    assert "\\ud800" in json.dumps(body)
    response = _raw_post(user, body)
    assert "500" not in CONTRACT["paths"][REPORTS]["post"]["responses"]
    assert response.status_code == 500
    assert response["Content-Type"].startswith("text/html")
    assert (LabReport.objects.count(), LabResult.objects.count()) == (0, 0)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    "times",
    [
        {"collected_at": "0001-01-01T00:00:00+14:00"},
        {"reported_at": "9999-12-31T23:59:59-14:00"},
    ],
)
def test_known_defect_date_at_the_edge_of_the_calendar_is_a_500(user, num, times):
    """Q1701: a date and time whose UTC value falls outside the years 1 to 9999 is a
    500 with an HTML body. On SQLite nothing is stored. On PostgreSQL the report IS
    stored and can then not be read back: its detail is a 500 too. The contract lists
    no 500 on purpose. When the endpoint answers 400 on both databases, this test
    fails: move the cases to the contract tests above."""
    response = _raw_post(user, {"results": [item(**times)]})
    assert "500" not in CONTRACT["paths"][REPORTS]["post"]["responses"]
    assert response.status_code == 500
    assert response["Content-Type"].startswith("text/html")
    if connection.vendor == "postgresql":
        stored = LabReport.objects.get(owner=user)
        api = APIClient(raise_request_exception=False)
        api.force_authenticate(user)
        for template in (DETAIL, FHIR, OMOP):
            assert api.get(url(template, stored.pk)).status_code == 500, template
    else:
        assert (LabReport.objects.count(), LabResult.objects.count()) == (0, 0)


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_known_defect_omop_value_as_number_loses_digits_on_postgresql(
    client, report, num
):
    """Q1699: the OMOP export writes the normalised value as a JSON float, as the
    contract says. A value of 20 significant digits, which PostgreSQL stores exactly,
    comes out with fewer digits; the reported value next to it stays exact text.
    SQLite refuses to store such a value (15 significant digits, Q843), so nothing
    is lost there. When the export writes the exact value, this test fails: change
    the type of `value_as_number` in the contract and move the case above."""
    exact = "12345678901234.123456"  # a test number
    if connection.vendor != "postgresql":
        with pytest.raises(ValidationError):
            add(report, num, exact, "u1")
        return
    stored = add(report, num, exact, "u1")
    assert stored.normalised_value == Decimal(exact)
    path = url(OMOP, report.pk)
    (row,) = matches("GET", path, client.get(path), 200)["rows"]
    assert Decimal(row["value_source_value"]) == Decimal(exact)
    assert isinstance(row["value_as_number"], float)
    assert Decimal(repr(row["value_as_number"])) != Decimal(exact)


# --- the statuses ---------------------------------------------------------------------


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_contract_lists_exactly_the_statuses_called_in_this_file():
    """A status added to or removed from the contract fails here until CALLED, the
    hand-kept list of the `matches(...)` and `fhir_matches(...)` calls above, and its
    call are updated."""
    listed = {
        (method.upper(), path, int(status))
        for path, operations in CONTRACT["paths"].items()
        for method, operation in operations.items()
        if method in check.METHODS
        for status in operation["responses"]
    }
    assert listed == CALLED


CALLED = {
    ("GET", COMPLETENESS, 200),
    ("GET", COMPLETENESS, 401),
    ("POST", REPORTS, 201),
    ("POST", REPORTS, 400),
    ("POST", REPORTS, 401),
    ("POST", REPORTS, 403),
    ("GET", DETAIL, 200),
    ("GET", DETAIL, 401),
    ("GET", DETAIL, 404),
    ("DELETE", DETAIL, 204),
    ("DELETE", DETAIL, 401),
    ("DELETE", DETAIL, 403),
    ("DELETE", DETAIL, 404),
    ("DELETE", DETAIL, 409),
    ("GET", FHIR, 200),
    ("GET", FHIR, 401),
    ("GET", FHIR, 404),
    ("GET", OMOP, 200),
    ("GET", OMOP, 401),
    ("GET", OMOP, 404),
    ("GET", CALCULATED, 200),
    ("GET", CALCULATED, 401),
    ("GET", CALCULATED, 404),
    ("GET", PHENOAGE, 200),
    ("GET", PHENOAGE, 400),
    ("GET", PHENOAGE, 401),
    ("GET", PHENOAGE, 404),
}

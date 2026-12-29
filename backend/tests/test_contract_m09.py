# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The M09 contract, written before the code (m09 s2): openspec/contracts/m09/api.json.

The invented examples in fixtures/m09/ are for the pages and the chart until the routes
exist. The tests of each route compare its real answer with the same contract.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.contracts import assert_matches_contract, check, load_contract

CONTRACT = load_contract(check.DEFAULT_ROOT / "m09" / "api.json")
SCHEMAS = CONTRACT["components"]["schemas"]
EXAMPLES = Path(__file__).parent / "fixtures" / "m09"
MAPPED = {
    "Result": {"x-fhir": "Observation", "x-omop": "MEASUREMENT"},
    "Span": {"x-omop": "DRUG_EXPOSURE"},
}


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

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests of tools/contracts/check.py and of the contract-test helper (x05 d0).

Fixture contracts only (backend/tests/fixtures/contracts/): no module contract exists
yet. The drift tests call a real endpoint through the Django test client.
"""

from __future__ import annotations

import ast
import copy
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from django.test import Client

from tests.contracts import (
    CHECK_SCRIPT,
    assert_matches_contract,
    check,
    load_contract,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "contracts"
GOOD = FIXTURES / "good" / "api.json"
LOINC = "/api/terminology/loinc/"
SAMPLE: dict[str, Any] = {"id": 1, "code": "99999-1", "status": "final"}


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECK_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _contract(schemas: dict[str, Any], paths: dict[str, Any] | None = None) -> Any:
    return {
        "openapi": "3.1.0",
        "paths": paths or {},
        "components": {"schemas": schemas},
    }


def _messages(doc: dict[str, Any]) -> list[str]:
    return [problem.line() for problem in check.check_document(doc, "c.json")]


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "api.json"
    path.write_text(text, encoding="utf-8")
    return path


# --- the contract check -------------------------------------------------------------


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_undefined_ref_fails_naming_file_and_schema():
    done = _run(str(FIXTURES / "undefined-ref.json"))
    assert done.returncode == 1
    assert "backend/tests/fixtures/contracts/undefined-ref.json" in done.stdout
    assert "schema Sample: at /properties/unit" in done.stdout
    assert "'#/components/schemas/MissingUnit' is not defined" in done.stdout
    assert "1 contract(s), 1 problem(s)" in done.stdout


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_unmapped_schema_fails_naming_file_and_schema():
    done = _run(str(FIXTURES / "unmapped-schema.json"))
    assert done.returncode == 1
    line = (
        "backend/tests/fixtures/contracts/unmapped-schema.json: schema Orphan: "
        "has none of x-fhir, x-omop, x-mapping: none"
    )
    assert line in done.stdout.splitlines()
    assert "schema Mapped" not in done.stdout


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_coded_field_without_code_system_fails():
    done = _run(str(FIXTURES / "coded-without-system.json"))
    assert done.returncode == 1
    assert "coded-without-system.json: schema Coded: at /properties/code" in done.stdout
    assert "without its code system (x-code-system)" in done.stdout


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_inline_schema_under_components_responses_is_checked():
    done = _run(str(FIXTURES / "response-schema.json"))
    assert done.returncode == 1
    place = (
        "response-schema.json: schema "
        "/components/responses/Error/content/application~1json/schema/properties/"
    )
    assert f"{place}code: coded field (x-coded: true) without its" in done.stdout
    assert f"{place}detail: keyword pattern is not validated" in done.stdout
    assert "1 contract(s), 2 problem(s)" in done.stdout


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_inline_object_schema_without_mapping_fails_naming_file_and_place():
    done = _run(str(FIXTURES / "inline-unmapped.json"))
    assert done.returncode == 1
    start = "backend/tests/fixtures/contracts/inline-unmapped.json: schema "
    unmapped = (
        "inline object schema has none of x-fhir, x-omop, x-mapping: none: "
        "state its mapping here or move it to components.schemas"
    )
    json_schema = "content/application~1json/schema"
    assert done.stdout.splitlines()[:-1] == [
        f"{start}/paths/~1fixture~1things~1/get/responses/200/{json_schema}/items: "
        f"{unmapped}",
        f"{start}/components/responses/Error/{json_schema}: {unmapped}",
    ]


# scenario: product-walkthrough::broken-or-unmapped-contract
@pytest.mark.parametrize(
    ("schema", "places"),
    [
        ({"type": "object"}, [""]),
        ({"type": ["object", "null"]}, [""]),
        ({"required": ["a"]}, [""]),
        ({"additionalProperties": {"type": "string"}}, [""]),
        ({"type": "object", "x-fhir": ""}, [""]),
        ({"type": "array", "items": {"properties": {}}}, ["/items"]),
        ({"oneOf": [{"type": "object"}, {"type": "null"}]}, ["/oneOf/0"]),
        ({"anyOf": [{"type": "object"}, {"properties": {}}]}, ["/anyOf/0", "/anyOf/1"]),
        ({"type": "object", "properties": {"in": {"type": "object"}}}, [""]),
        ({"type": "object", "x-mapping": "none"}, []),
        ({"type": "array", "items": {"type": "object", "x-omop": "person"}}, []),
        ({"type": "array", "items": {"$ref": "#/components/schemas/R"}}, []),
        ({"$ref": "#/components/schemas/R"}, []),
        ({"type": "string"}, []),
        ({}, []),
    ],
)
def test_inline_object_schema_must_state_its_mapping(schema, places):
    content = {"application/json": {"schema": schema}}
    paths = {"/x/": {"get": {"responses": {"200": {"content": content}}}}}
    doc = _contract({"R": {"x-fhir": "Observation"}}, paths)
    doc["components"]["parameters"] = {
        "P": {"name": "p", "in": "query", **content["application/json"]}
    }
    root = "/paths/~1x~1/get/responses/200/content/application~1json/schema"
    lines = _messages(doc)
    assert all(": inline object schema " in line for line in lines)
    assert [line.split(": ")[1] for line in lines] == [
        f"schema {start}{place}"
        for start in (root, "/components/parameters/P/schema")
        for place in places
    ]


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_ref_that_is_not_a_schema_or_a_response_fails():
    done = _run(str(FIXTURES / "mistyped-ref.json"))
    assert done.returncode == 1
    start = "backend/tests/fixtures/contracts/mistyped-ref.json: schema "
    wrong = "does not name an entry of components.schemas"
    assert done.stdout.splitlines()[:-1] == [
        f"{start}/paths/~1fixture~1things~1/get/responses/200: $ref "
        "'#/components/schemas/Thing' does not name an entry of components.responses",
        f"{start}Thing: at /properties/unit: $ref '#/components/schemas' {wrong}",
        f"{start}Thing: at /properties/error: $ref '#/components/responses/Error' "
        f"{wrong}",
        f"{start}Thing: at /properties/title: $ref '#/info/title' {wrong}",
        f"{start}Thing: at /properties/inner: $ref "
        f"'#/components/schemas/Thing/properties/unit' {wrong}",
    ]


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_ref_loop_with_no_property_or_item_between_fails():
    done = _run(str(FIXTURES / "ref-loop.json"))
    assert done.returncode == 1
    start = "backend/tests/fixtures/contracts/ref-loop.json: schema "
    loop = "$ref loop: the schema refers to itself with no property or item between"
    assert done.stdout.splitlines()[:-1] == [
        f"{start}First: {loop}",
        f"{start}Second: {loop}",
    ]


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_unparsable_contract_fails_naming_the_file():
    done = _run(str(FIXTURES / "unparsable.json"))
    assert done.returncode == 1
    assert "unparsable.json: is not valid JSON" in done.stdout


# scenario: product-walkthrough::broken-or-unmapped-contract
def test_good_fixture_passes():
    done = _run(str(GOOD))
    assert done.returncode == 0, done.stdout
    assert done.stdout == "contract check: 1 contract(s), 0 problem(s)\n"


def test_repo_passes_and_says_how_many_contracts_it_read():
    done = _run()
    assert done.returncode == 0, done.stdout
    assert "contract(s), 0 problem(s)" in done.stdout


def test_missing_root_passes_with_a_summary(tmp_path):
    done = _run("--root", str(tmp_path / "absent"))
    assert done.returncode == 0
    assert done.stdout == "contract check: 0 contract(s), 0 problem(s)\n"


def test_root_is_scanned_one_api_json_per_module(tmp_path):
    (tmp_path / "m01").mkdir()
    (tmp_path / "m01" / "api.json").write_text(GOOD.read_text(encoding="utf-8"))
    (tmp_path / "m02").mkdir()
    (tmp_path / "m02" / "api.yaml").write_text("openapi: 3.1.0\n")
    files, problems = check.discover(tmp_path)
    assert files == [tmp_path / "m01" / "api.json"]
    assert sorted(p.message for p in problems) == [
        "YAML is not read: write the contract as JSON",
        "has no api.json",
    ]
    assert check.main(["--root", str(tmp_path)]) == 1


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("[]", "is not a JSON object"),
        ('{"openapi": "3.0.3"}', "is not OpenAPI 3.1 (openapi: '3.0.3')"),
        ('{"swagger": "2.0"}', "is not OpenAPI 3.1 (openapi: None)"),
        ('{"openapi": "3.1.0", "a": 1, "a": 2}', "object key written twice: a"),
        ("��", "is not valid JSON"),
    ],
)
def test_file_that_is_not_an_openapi_31_object(tmp_path, text, message):
    problems = check.check_file(_write(tmp_path, text))
    assert len(problems) == 1
    assert problems[0].schema == ""
    assert message in problems[0].message


def test_file_that_cannot_be_read(tmp_path):
    (problem,) = check.check_file(tmp_path / "absent.json")
    assert problem.message.startswith("cannot be read")
    bad = tmp_path / "latin.json"
    bad.write_bytes(b'{"openapi": "3.1.0", "x": "\xe9"}')
    (problem,) = check.check_file(bad)
    assert problem.message.startswith("cannot be read")


def test_ref_outside_the_file_or_not_text_fails():
    doc = _contract(
        {
            "A": {"x-mapping": "none", "$ref": "other.json#/components/schemas/B"},
            "B": {"x-mapping": "none", "$ref": 7},
        }
    )
    assert _messages(doc) == [
        "c.json: schema A: $ref 'other.json#/components/schemas/B' does not point "
        "inside this file",
        "c.json: schema B: $ref is not a string",
    ]


def test_ref_under_paths_is_named_by_its_place():
    paths = {"/x/": {"get": {"responses": {"200": {"$ref": "#/components/nope"}}}}}
    (line,) = _messages(_contract({}, paths))
    assert line == (
        "c.json: schema /paths/~1x~1/get/responses/200: "
        "$ref '#/components/nope' is not defined in this file"
    )


def test_response_ref_must_reach_the_response_itself():
    ref = {"$ref": "#/components/responses/A"}
    doc = _contract({}, {"/x/": {"get": {"responses": {"200": ref}}}})
    doc["components"]["responses"] = {
        "A": {"$ref": "#/components/responses/B"},
        "B": {"description": "No body."},
    }
    assert _messages(doc) == [
        "c.json: schema /paths/~1x~1/get/responses/200: $ref "
        "'#/components/responses/A' points to another $ref, not to the response itself"
    ]


def test_ref_outside_a_schema_or_response_must_point_to_an_object():
    paths = {"/x/": {"parameters": [{"$ref": "#/openapi"}, {"$ref": "#/info"}]}}
    doc = {**_contract({}, paths), "info": {"title": "t"}}
    assert _messages(doc) == [
        "c.json: schema /paths/~1x~1/parameters/0: $ref '#/openapi' does not point "
        "to an object"
    ]


def test_property_named_ref_is_not_a_reference():
    text = {"type": "string"}
    named = {"x-mapping": "none", "properties": {"$ref": text, "id": text}}
    inline = {"x-mapping": "none", "properties": {"$ref": {"type": "integer"}}}
    content = {"application/json": {"schema": inline}}
    paths = {"/r/": {"get": {"responses": {"200": {"content": content}}}}}
    contract = _contract({"R": named}, paths)
    assert _messages(contract) == []
    assert_matches_contract(contract, "GET", "/r/", 200, {"$ref": 1})
    assert "$.$ref: expected integer, got string" in _drift(
        contract, "GET", "/r/", 200, {"$ref": "#/nope"}
    )


@pytest.mark.parametrize("keyword", ["examples", "default", "enum", "const"])
def test_ref_in_schema_data_is_not_a_reference(keyword):
    data = [{"$ref": "#/nope"}, {"$ref": 7}]
    field = {keyword: data[0] if keyword in ("default", "const") else data}
    doc = _contract({"R": {"x-mapping": "none", "properties": {"f": field}}})
    assert _messages(doc) == []


def test_ref_in_example_data_is_not_a_reference():
    data = {"$ref": "#/nope", "nested": [{"$ref": 7}]}
    media = {"example": data, "examples": {"e": {"value": data}}}
    paths = {"/x/": {"get": {"responses": {"200": {"content": {"a/b": media}}}}}}
    doc = _contract({}, paths)
    doc["components"]["examples"] = {"E": {"value": data}}
    assert _messages(doc) == []


def test_ref_beside_example_data_is_still_checked():
    parameter = {"$ref": "#/components/parameters/Absent", "example": {"$ref": 7}}
    doc = _contract({}, {"/x/": {"parameters": [parameter]}})
    doc["components"]["requestBodies"] = {"B": {"$ref": "#/components/nope"}}
    assert _messages(doc) == [
        "c.json: schema /paths/~1x~1/parameters/0: $ref "
        "'#/components/parameters/Absent' is not defined in this file",
        "c.json: schema /components/requestBodies/B: $ref '#/components/nope' is "
        "not defined in this file",
    ]


def test_schema_named_with_a_slash_is_followed_in_a_loop():
    looped = {"x-mapping": "none", "$ref": "#/components/schemas/a~1b"}
    assert _messages(_contract({"a/b": looped})) == [
        "c.json: schema a/b: $ref loop: the schema refers to itself with no property "
        "or item between"
    ]


def test_ref_pointer_escapes_are_resolved():
    doc = {"a/b": {"c~d": 5}}
    assert check.resolve(doc, "#/a~1b/c~0d") == 5
    with pytest.raises(LookupError):
        check.resolve(doc, "#/a~1b/c~0d/e")


@pytest.mark.parametrize(
    ("schema", "message"),
    [
        ({"x-fhir": "Observation"}, None),
        ({"x-omop": ["measurement", "observation"]}, None),
        ({"x-mapping": "none"}, None),
        ({}, "has none of x-fhir, x-omop, x-mapping: none"),
        ({"x-fhir": ""}, "x-fhir must be a non-empty string or list of strings"),
        ({"x-omop": []}, "x-omop must be a non-empty string or list of strings"),
        ({"x-omop": [" "]}, "x-omop must be a non-empty string or list of strings"),
        ({"x-fhir": True}, "x-fhir must be a non-empty string or list of strings"),
        ({"x-mapping": "todo"}, "x-mapping accepts only the value none"),
        (
            {"x-mapping": "none", "x-fhir": "Observation"},
            "states x-mapping: none and x-fhir together",
        ),
        ("text", "is not an object"),
    ],
)
def test_mapping_statement(schema, message):
    assert check.mapping_problem(schema) == message


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ({"x-coded": True, "x-code-system": "http://loinc.org"}, None),
        ({"x-coded": True, "x-code-system": ["http://loinc.org"]}, None),
        ({"x-coded": False}, None),
        ({"x-coded": True, "x-code-system": ""}, "without its code system"),
        ({"x-coded": "yes"}, "x-coded must be true or false"),
        ({"x-code-system": "http://loinc.org"}, "x-code-system without x-coded: true"),
        ({"nullable": True}, "nullable is not OpenAPI 3.1"),
        ({"pattern": "^a"}, "keyword pattern is not validated by the contract tests"),
        ({"allOf": [{}]}, "keyword allOf is not validated by the contract tests"),
        ({"type": "text"}, "type 'text' is not a JSON Schema type"),
        ({"type": ["string", 3]}, "is not a JSON Schema type"),
        ({"properties": []}, "properties is not an object"),
        ({"required": "id"}, "required is not a list of property names"),
        ({"required": [1]}, "required is not a list of property names"),
        ({"enum": []}, "enum is not a non-empty list"),
        ({"oneOf": {}}, "oneOf is not a non-empty list"),
        ({"additionalProperties": 1}, "additionalProperties is neither true, false"),
        ({"additionalProperties": False}, None),
        ({"type": "object", "oneOf": [{}]}, "oneOf is combined with type object"),
        ({"anyOf": [{}], "required": ["a"]}, "anyOf is combined with type object"),
        (
            {"$ref": "#/components/schemas/R", "properties": {}},
            "$ref is combined with type object",
        ),
        (
            {"$ref": "#/components/schemas/R", "type": ["object", "null"]},
            "$ref is combined with type object",
        ),
        ({"$ref": "#/components/schemas/R", "description": "d"}, None),
        ({"type": "string", "anyOf": [{"const": "a"}, {"const": "b"}]}, None),
        ({"description": "d", "format": "date", "x-note": 1}, None),
    ],
)
def test_schema_rules_apply_to_nested_fields(field, message):
    doc = _contract({"R": {"x-mapping": "none", "properties": {"f": field}}})
    lines = _messages(doc)
    if message is None:
        assert lines == []
    else:
        assert len(lines) == 1
        assert lines[0].startswith("c.json: schema R: at /properties/f: ")
        assert message in lines[0]


@pytest.mark.parametrize("keyword", ["items", "additionalProperties"])
def test_schema_rules_reach_items_and_additional_properties(keyword):
    doc = _contract({"R": {"x-mapping": "none", keyword: {"x-coded": True}}})
    (line,) = _messages(doc)
    assert line.startswith(f"c.json: schema R: at /{keyword}: coded field")


@pytest.mark.parametrize("keyword", ["oneOf", "anyOf"])
def test_schema_rules_reach_alternatives(keyword):
    doc = _contract({"R": {"x-mapping": "none", keyword: [{}, {"minimum": 1}, 5]}})
    assert _messages(doc) == [
        f"c.json: schema R: at /{keyword}/1: keyword minimum is not validated by "
        "the contract tests",
        f"c.json: schema R: at /{keyword}/2: is not a schema object",
    ]


def test_inline_schema_under_paths_is_checked():
    content = {"application/json": {"schema": {"maxLength": 3}}}
    paths = {"/x/": {"get": {"responses": {"200": {"content": content}}}}}
    (line,) = _messages(_contract({}, paths))
    assert "/paths/~1x~1/get/responses/200/content/application~1json/schema" in line
    assert "keyword maxLength is not validated" in line


def test_inline_schema_is_checked_wherever_a_schema_key_sits():
    bad = {"schema": {"minimum": 1}}
    doc = _contract({}, {"/x/": {"parameters": [{"name": "n", "in": "query", **bad}]}})
    doc["components"]["parameters"] = {"P": {"name": "p", "in": "query", **bad}}
    doc["components"]["headers"] = {"H": bad}
    doc["components"]["examples"] = {"E": {"value": bad}}
    media = {"example": bad, "examples": {"e": {"value": bad}}}
    doc["components"]["responses"] = {"R": {"content": {"application/json": media}}}
    assert _messages(doc) == [
        f"c.json: schema {place}: keyword minimum is not validated by the contract "
        "tests"
        for place in (
            "/paths/~1x~1/parameters/0/schema",
            "/components/parameters/P/schema",
            "/components/headers/H/schema",
        )
    ]


def test_property_named_schema_is_reported_once():
    named = {"x-mapping": "none", "properties": {"schema": {"minimum": 1}}}
    inline = {"x-mapping": "none", "properties": {"schema": {"maximum": 1}}}
    content = {"application/json": {"schema": inline}}
    paths = {"/x/": {"get": {"responses": {"200": {"content": content}}}}}
    assert len(_messages(_contract({"R": named}, paths))) == 2


def test_components_of_the_wrong_shape_hold_no_schema():
    assert _messages({"openapi": "3.1.0", "components": []}) == []
    assert _messages({"openapi": "3.1.0", "components": {"schemas": []}}) == []


def test_check_script_imports_only_the_standard_library():
    tree = ast.parse(CHECK_SCRIPT.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    assert modules <= set(sys.stdlib_module_names)


# --- the contract-test helper -------------------------------------------------------


@pytest.fixture(scope="module")
def good() -> dict[str, Any]:
    return load_contract(GOOD)


def _drift(contract: dict[str, Any], *call: Any) -> str:
    with pytest.raises(AssertionError) as caught:
        assert_matches_contract(contract, *call)
    return str(caught.value)


def _sample_drift(good: dict[str, Any], **changes: Any) -> str:
    return _drift(good, "GET", "/fixture/samples/7/", 200, {**SAMPLE, **changes})


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_real_response_matching_its_contract_passes(db, good):
    response = Client().get(LOINC, {"q": "glucose"})
    assert response.status_code == 401
    assert_matches_contract(good, "GET", LOINC, response.status_code, response.json())


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_real_response_drifting_from_its_contract_names_endpoint_and_property(db):
    contract = load_contract(FIXTURES / "drifted-response.json")
    response = Client().get(LOINC, {"q": "glucose"})
    message = _drift(contract, "GET", LOINC, response.status_code, response.json())
    assert message.splitlines() == [
        "GET /api/terminology/loinc/ -> 401: response drifts from the contract:",
        "  $.code: required property is missing",
        "  $.detail: expected integer, got string",
    ]


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_real_status_missing_from_the_contract_fails(db, good):
    response = Client().post(LOINC)
    assert response.status_code == 401
    message = _drift(good, "POST", LOINC, response.status_code, response.json())
    assert message == (
        "POST /api/terminology/loinc/ -> 401: the method is not in the contract "
        "for this path"
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("call", "message"),
    [
        (("GET", "/api/absent/", 200, {}), "the path is not in the contract"),
        (("GET", "/fixture/samples//", 200, {}), "the path is not in the contract"),
        (
            ("GET", LOINC, 200, {}),
            "status 200 is not in the contract (documented: 401)",
        ),
        (("PUT", LOINC, 401, {}), "the method is not in the contract for this path"),
    ],
)
def test_endpoint_or_status_missing_from_the_contract_fails(good, call, message):
    assert _drift(good, *call) == f"{call[0]} {call[1]} -> {call[2]}: {message}"


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_full_response_matching_every_keyword_passes(good):
    full = {
        **SAMPLE,
        "kind": "sample",
        "note": None,
        "value": 1.5,
        "flag": False,
        "parent": {**SAMPLE, "parent": None},
        "reading": "high",
        "tags": ["a", "b"],
        "unit": {"code": "mg/dL"},
        "labels": {"a": "b"},
        "extra": {"anything": [1, {"x": None}]},
    }
    assert_matches_contract(good, "GET", "/fixture/samples/7/?page=2", 200, full)
    assert_matches_contract(good, "get", "/fixture/samples/", 200, [full, SAMPLE])
    assert_matches_contract(good, "GET", "/fixture/samples/", 200, [])
    assert_matches_contract(good, "DELETE", "/fixture/samples/7/", 204, None)


# scenario: product-walkthrough::api-drifts-from-its-contract
@pytest.mark.parametrize(
    ("changes", "line"),
    [
        ({"id": "1"}, "$.id: expected integer, got string"),
        ({"id": True}, "$.id: expected integer, got boolean"),
        ({"id": 1.0}, "$.id: expected integer, got number"),
        ({"value": True}, "$.value: expected number, got boolean"),
        ({"value": "1.5"}, "$.value: expected number, got string"),
        ({"flag": 0}, "$.flag: expected boolean, got integer"),
        ({"flag": None}, "$.flag: expected boolean, got null"),
        ({"note": 3}, "$.note: expected string or null, got integer"),
        ({"status": "draft"}, "$.status: 'draft' is not one of"),
        ({"kind": "other"}, "$.kind: 'other' is not 'sample'"),
        ({"tags": "a"}, "$.tags: expected array, got string"),
        ({"tags": ["a", 2]}, "$.tags[1]: expected string, got integer"),
        ({"unit": {}}, "$.unit.code: required property is missing"),
        ({"unit": []}, "$.unit: expected object, got array"),
        ({"unit": {"code": "g", "name": "gram"}}, "$.unit.name: property is not in"),
        ({"labels": {"a": 1}}, "$.labels.a: expected string, got integer"),
        ({"surprise": 1}, "$.surprise: property is not in the contract"),
        ({"parent": {"id": 2}}, "$.parent: no alternative of oneOf matches ("),
        ({"reading": None}, "$.reading: no alternative of anyOf matches ("),
    ],
)
def test_drifted_property_is_named(good, changes, line):
    message = _sample_drift(good, **changes)
    assert message.startswith("GET /fixture/samples/7/ -> 200: response drifts")
    assert any(row.startswith(f"  {line}") for row in message.splitlines())
    assert len(message.splitlines()) == 2


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_no_matching_alternative_says_why_each_one_failed(good):
    assert _sample_drift(good, parent={"id": 2}).splitlines()[1] == (
        "  $.parent: no alternative of oneOf matches ($.parent.code: required "
        "property is missing; $.parent: expected null, got object)"
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_missing_required_property_and_list_item_are_named(good):
    assert "$.status: required property is missing" in _drift(
        good, "GET", "/fixture/samples/7/", 200, {"id": 1, "code": "99999-1"}
    )
    listing = [SAMPLE, {**SAMPLE, "unit": {"code": 5}}]
    message = _drift(good, "GET", "/fixture/samples/", 200, listing)
    assert "  $[1].unit.code: expected string, got integer" in message
    assert "$: expected array, got object" in _drift(
        good, "GET", "/fixture/samples/", 200, SAMPLE
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_body_where_the_contract_documents_none_is_drift(good):
    message = _drift(good, "DELETE", "/fixture/samples/7/", 204, {"ok": True})
    assert "$: the contract documents no body for this status" in message
    assert "$: expected object, got null" in _drift(
        good, "GET", "/fixture/samples/7/", 200, None
    )


def test_enum_and_const_compare_json_types():
    schema = {"x-mapping": "none", "properties": {"n": {"enum": [1, "a"]}}}
    schema["properties"]["c"] = {"const": 0}
    content = {"application/json": {"schema": {"$ref": "#/components/schemas/R"}}}
    paths = {"/r/": {"get": {"responses": {"200": {"content": content}}}}}
    contract = _contract({"R": schema}, paths)
    assert_matches_contract(contract, "GET", "/r/", 200, {"n": 1, "c": 0})
    assert "$.n: True is not one of [1, 'a']" in _drift(
        contract, "GET", "/r/", 200, {"n": True}
    )
    assert "$.c: False is not 0" in _drift(contract, "GET", "/r/", 200, {"c": False})


def test_one_of_matching_twice_is_drift():
    both = {"oneOf": [{"type": "number"}, {"type": "integer"}]}
    paths = {
        "/r/": {
            "get": {
                "responses": {
                    "200": {"content": {"application/json": {"schema": both}}}
                }
            }
        }
    }
    contract = _contract({}, paths)
    assert_matches_contract(contract, "GET", "/r/", 200, 1.5)
    assert "$: 2 alternatives of oneOf match, not one" in _drift(
        contract, "GET", "/r/", 200, 1
    )


def test_contract_faults_met_while_validating_are_failures(good):
    broken = copy.deepcopy(good)
    broken["paths"]["/fixture/samples/{key}/"] = broken["paths"][
        "/fixture/samples/{id}/"
    ]
    assert "the path matches several templates" in _drift(
        broken, "GET", "/fixture/samples/7/", 200, SAMPLE
    )
    broken = copy.deepcopy(good)
    broken["components"]["schemas"]["Unit"] = {"$ref": "#/components/schemas/Unit"}
    assert "the contract has a $ref loop through #/components/schemas/Unit" in (
        _sample_drift(broken, unit={"code": "g"})
    )
    broken = copy.deepcopy(good)
    del broken["components"]["schemas"]["Unit"]
    assert "'#/components/schemas/Unit' is not defined in this file" in (
        _sample_drift(broken, unit={"code": "g"})
    )
    broken = copy.deepcopy(good)
    broken["paths"][LOINC]["get"]["responses"]["401"] = {"content": {"text/csv": {}}}
    assert "the contract has no application/json schema for this status" in _drift(
        broken, "GET", LOINC, 401, {}
    )


# scenario: product-walkthrough::api-drifts-from-its-contract
def test_alternatives_that_are_objects_give_no_false_drift():
    flag = {"type": "boolean"}
    cat = {"type": "object", "required": ["meow"], "properties": {"meow": flag}}
    dog = {"type": "object", "required": ["bark"], "properties": {"bark": flag}}
    pet = {"x-mapping": "none", "oneOf": [cat, {"$ref": "#/components/schemas/Dog"}]}
    content = {"application/json": {"schema": {"$ref": "#/components/schemas/Pet"}}}
    paths = {"/pet/": {"get": {"responses": {"200": {"content": content}}}}}
    contract = _contract({"Pet": pet, "Dog": {"x-mapping": "none", **dog}}, paths)
    assert _messages(contract) == []
    assert_matches_contract(contract, "GET", "/pet/", 200, {"meow": True})
    assert_matches_contract(contract, "GET", "/pet/", 200, {"bark": False})
    message = _drift(contract, "GET", "/pet/", 200, {"bark": False, "tail": 1})
    assert "$.tail: property is not in the contract" in message


def test_helper_refuses_a_ref_that_is_not_an_object(good):
    broken = copy.deepcopy(good)
    sample = broken["components"]["schemas"]["Sample"]
    sample["properties"]["unit"] = {"$ref": "#/info/title"}
    assert _sample_drift(broken, unit={"code": "g"}) == (
        "GET /fixture/samples/7/ -> 200: $ref '#/info/title' does not point to an "
        "object"
    )


def test_exact_path_wins_over_a_template(good):
    exact = copy.deepcopy(good)
    exact["paths"]["/fixture/samples/latest/"] = {
        "get": {"responses": {"200": {"description": "No body."}}}
    }
    assert_matches_contract(exact, "GET", "/fixture/samples/latest/", 200, None)


def test_load_contract_refuses_a_contract_the_check_fails():
    with pytest.raises(AssertionError) as caught:
        load_contract(FIXTURES / "unmapped-schema.json")
    assert "unmapped-schema.json: schema Orphan: has none of" in str(caught.value)


def test_good_fixture_is_valid_json_with_no_repeated_key():
    assert json.loads(GOOD.read_text(encoding="utf-8")) == check.load(GOOD)

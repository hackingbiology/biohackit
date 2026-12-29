# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Contract-test helper (x05 d0, Q840): validate a real API response against a contract.

A helper, not a test. Standard library only. Use (docs/CONTRACTS.md):

    contract = load_contract(path_to_api_json)
    response = client.get("/api/things/")
    assert_matches_contract(
        contract, "GET", "/api/things/", response.status_code, response.json()
    )

On drift it raises AssertionError naming the endpoint and each property path. An
endpoint or a status missing from the contract is a failure too. The keywords read
are the ones tools/contracts/check.py accepts (`VALIDATED` there); the check refuses
any other keyword, and any `$ref` that is not a schema or a response, in every schema
of the file, so nothing written in a contract is silently skipped here. Load the
contract with `load_contract`, which runs that check first.
Stricter than JSON Schema on purpose: a property the contract does not list is drift
unless the schema sets `additionalProperties`, and `1.0` is not an integer.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

CHECK_SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "contracts" / "check.py"
JSON_MEDIA = "application/json"
NO_BODY = object()

Contract = dict[str, Any]


def _load_check() -> ModuleType:
    spec = importlib.util.spec_from_file_location("contracts_check", CHECK_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Registered before exec: dataclasses look the module up while it is being built.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


check = _load_check()


def load_contract(path: Path) -> Contract:
    """The contract at path; AssertionError when the contract check finds a problem."""
    problems = check.check_file(path)
    if problems:
        raise AssertionError("\n".join(problem.line() for problem in problems))
    loaded: Contract = check.load(path)
    return loaded


def _template_matches(template: str, path: str) -> bool:
    wanted, given = template.split("/"), path.split("/")
    return len(wanted) == len(given) and all(
        w == g or (w.startswith("{") and w.endswith("}") and g != "")
        for w, g in zip(wanted, given, strict=True)
    )


def _path_item(contract: Contract, path: str) -> dict[str, Any]:
    paths: dict[str, Any] = contract.get("paths", {})
    if path in paths:
        found: dict[str, Any] = paths[path]
        return found
    templates = sorted(t for t in paths if _template_matches(t, path))
    if not templates:
        raise AssertionError("the path is not in the contract")
    if len(templates) > 1:
        raise AssertionError(f"the path matches several templates: {templates}")
    item: dict[str, Any] = paths[templates[0]]
    return item


def _deref(contract: Contract, node: dict[str, Any]) -> dict[str, Any]:
    if "$ref" not in node:
        return node
    ref = node["$ref"]
    try:
        target = check.resolve(contract, ref)
    except LookupError as exc:
        raise AssertionError(str(exc)) from exc
    if not isinstance(target, dict):
        raise AssertionError(f"$ref {ref!r} does not point to an object")
    found: dict[str, Any] = target
    return found


def _response_schema(contract: Contract, method: str, path: str, status: int) -> Any:
    """The JSON schema of the response, or NO_BODY when the contract documents none."""
    operation = _path_item(contract, path).get(method.lower())
    if not isinstance(operation, dict):
        raise AssertionError("the method is not in the contract for this path")
    responses: dict[str, Any] = operation.get("responses", {})
    if str(status) not in responses:
        documented = ", ".join(sorted(responses)) or "none"
        raise AssertionError(
            f"status {status} is not in the contract (documented: {documented})"
        )
    response = _deref(contract, responses[str(status)])
    if "content" not in response:
        return NO_BODY
    media = response["content"].get(JSON_MEDIA)
    if not isinstance(media, dict) or "schema" not in media:
        raise AssertionError(f"the contract has no {JSON_MEDIA} schema for this status")
    return media["schema"]


def _is_type(name: str, value: Any) -> bool:
    if name == "null":
        return value is None
    if name == "boolean":
        return isinstance(value, bool)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, int | float) and not isinstance(value, bool)
    kinds: dict[str, type] = {"string": str, "array": list, "object": dict}
    return isinstance(value, kinds[name])


def _type_name(value: Any) -> str:
    names = ("null", "boolean", "integer", "number", "string", "array", "object")
    return next(name for name in names if _is_type(name, value))


def _same(expected: Any, value: Any) -> bool:
    """Equal and of the same JSON type (in Python `True == 1`)."""
    return type(expected) is type(value) and bool(expected == value)


def _value_drifts(schema: dict[str, Any], value: Any, where: str) -> list[str]:
    drifts: list[str] = []
    if "type" in schema:
        declared = schema["type"]
        allowed = declared if isinstance(declared, list) else [declared]
        if not any(_is_type(name, value) for name in allowed):
            expected = " or ".join(allowed)
            drifts.append(f"{where}: expected {expected}, got {_type_name(value)}")
    if "enum" in schema and not any(_same(e, value) for e in schema["enum"]):
        drifts.append(f"{where}: {value!r} is not one of {schema['enum']!r}")
    if "const" in schema and not _same(schema["const"], value):
        drifts.append(f"{where}: {value!r} is not {schema['const']!r}")
    return drifts


def _object_drifts(
    contract: Contract, schema: dict[str, Any], value: dict[str, Any], where: str
) -> list[str]:
    properties: dict[str, Any] = schema.get("properties", {})
    extra = schema.get("additionalProperties", False)
    drifts = [
        f"{where}.{name}: required property is missing"
        for name in schema.get("required", [])
        if name not in value
    ]
    for name, item in value.items():
        if name in properties:
            drifts += _drifts(contract, properties[name], item, f"{where}.{name}", ())
        elif isinstance(extra, dict):
            drifts += _drifts(contract, extra, item, f"{where}.{name}", ())
        elif extra is not True:
            drifts.append(f"{where}.{name}: property is not in the contract")
    return drifts


def _choice_drifts(
    contract: Contract,
    schema: dict[str, Any],
    value: Any,
    where: str,
    seen: tuple[str, ...],
) -> list[str]:
    drifts: list[str] = []
    for key in ("oneOf", "anyOf"):
        if key not in schema:
            continue
        results = [_drifts(contract, alt, value, where, seen) for alt in schema[key]]
        matching = sum(1 for result in results if not result)
        if matching == 0:
            firsts = "; ".join(result[0] for result in results)
            drifts.append(f"{where}: no alternative of {key} matches ({firsts})")
        elif key == "oneOf" and matching > 1:
            drifts.append(f"{where}: {matching} alternatives of oneOf match, not one")
    return drifts


def _drifts(
    contract: Contract,
    schema: dict[str, Any],
    value: Any,
    where: str,
    seen: tuple[str, ...],
) -> list[str]:
    """One line per difference between value and schema; `seen` stops a $ref loop."""
    drifts: list[str] = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if ref in seen:
            raise AssertionError(f"the contract has a $ref loop through {ref}")
        target = _deref(contract, schema)
        drifts += _drifts(contract, target, value, where, (*seen, ref))
    drifts += _value_drifts(schema, value, where)
    drifts += _choice_drifts(contract, schema, value, where, seen)
    if isinstance(value, dict) and check.describes_object(schema):
        drifts += _object_drifts(contract, schema, value, where)
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            drifts += _drifts(contract, schema["items"], item, f"{where}[{index}]", ())
    return drifts


def response_drifts(
    contract: Contract, method: str, path: str, status: int, response_json: Any
) -> list[str]:
    """The differences between a response and the contract, one line per property."""
    schema = _response_schema(contract, method, path.split("?", 1)[0], status)
    if schema is NO_BODY:
        if response_json is None:
            return []
        return ["$: the contract documents no body for this status"]
    return _drifts(contract, schema, response_json, "$", ())


def assert_matches_contract(
    contract: Contract, method: str, path: str, status: int, response_json: Any
) -> None:
    """Raise AssertionError naming the endpoint and each property that drifted.

    `response_json` is the decoded JSON body, or None for a response without a body.
    """
    endpoint = f"{method.upper()} {path} -> {status}"
    try:
        drifts = response_drifts(contract, method, path, status, response_json)
    except AssertionError as exc:
        raise AssertionError(f"{endpoint}: {exc}") from None
    if drifts:
        lines = "\n".join(f"  {line}" for line in drifts)
        raise AssertionError(f"{endpoint}: response drifts from the contract:\n{lines}")

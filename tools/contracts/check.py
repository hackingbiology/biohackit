# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check the per-module API contracts (x05 d0, Q840). Standard library only.

Usage: check.py [--root DIR] [FILE ...]
With no FILE, every module directory under DIR (default openspec/contracts/) must hold
one `api.json`: an OpenAPI 3.1 document written as JSON. A missing DIR passes.
Fails (exit 1) and names the file and the schema on:
- input that is not JSON, repeats an object key, or is not an OpenAPI 3.1 object;
- a `$ref` that does not resolve inside the same file, a schema `$ref` that is not an
  entry of `components.schemas`, a response `$ref` that is not an entry of
  `components.responses`, or a schema that refers to itself with no property or item
  in between;
- a `components.schemas` entry, or an object schema written inline under a `schema`
  key elsewhere, with none of `x-fhir`, `x-omop`, `x-mapping: none`;
- a coded field (`x-coded: true`) without its code system (`x-code-system`);
- a schema keyword, or a combination of keywords, the contract-test helper
  (backend/tests/contracts.py) does not validate, so a contract can never promise
  more than the tests check. Schemas are read in `components.schemas` and under every
  `schema` key elsewhere in the file (`paths`, `components.responses`, ...).
Format and keys: docs/CONTRACTS.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = ROOT / "openspec" / "contracts"
CONTRACT_NAME = "api.json"
YAML_SUFFIXES = {".yaml", ".yml"}
TYPES = {"null", "boolean", "integer", "number", "string", "array", "object"}
# Keywords the helper validates, and keywords that only describe (never validated).
VALIDATED = {
    "$ref",
    "type",
    "enum",
    "const",
    "properties",
    "required",
    "additionalProperties",
    "items",
    "oneOf",
    "anyOf",
}
DESCRIPTIVE = {
    "title",
    "description",
    "format",
    "examples",
    "default",
    "deprecated",
    "readOnly",
    "writeOnly",
}
SCHEMAS = "/components/schemas/"
OBJECT_KEYWORDS = {"properties", "required", "additionalProperties"}
COMBINERS = ("$ref", "oneOf", "anyOf")
EXAMPLE_KEYS = {"example", "examples"}
INLINE_ADVICE = "state its mapping here or move it to components.schemas"
METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


class ContractError(ValueError):
    """The file cannot be read as an OpenAPI 3.1 JSON document."""


@dataclass(frozen=True)
class Problem:
    file: str
    schema: str
    message: str

    def line(self) -> str:
        where = f"schema {self.schema}: " if self.schema else ""
        return f"{self.file}: {where}{self.message}"


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise ContractError(f"object key written twice: {', '.join(repeated)}")
    return dict(pairs)


def load(path: Path) -> dict[str, Any]:
    """The contract as a dict; ContractError when it is not OpenAPI 3.1 JSON."""
    try:
        text = path.read_text(encoding="utf-8")
        doc = json.loads(text, object_pairs_hook=_no_duplicates)
    except (OSError, UnicodeDecodeError) as exc:
        raise ContractError(f"cannot be read: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"is not valid JSON: {exc}") from exc
    if not isinstance(doc, dict):
        raise ContractError("is not a JSON object")
    version = doc.get("openapi")
    if not isinstance(version, str) or not version.startswith("3.1."):
        raise ContractError(f"is not OpenAPI 3.1 (openapi: {version!r})")
    return doc


def resolve(doc: dict[str, Any], ref: str) -> Any:
    """The node a local `$ref` (`#/a/b`) points to; LookupError when there is none."""
    if not ref.startswith("#/"):
        raise LookupError(f"$ref {ref!r} does not point inside this file")
    node: Any = doc
    for raw in ref[2:].split("/"):
        key = _unescape(raw)
        if not isinstance(node, dict) or key not in node:
            raise LookupError(f"$ref {ref!r} is not defined in this file")
        node = node[key]
    return node


def _escape(key: str) -> str:
    return key.replace("~", "~0").replace("/", "~1")


def _unescape(raw: str) -> str:
    return raw.replace("~1", "/").replace("~0", "~")


def _split(pointer: str) -> tuple[str, str]:
    """(schema name, place inside it) for a JSON pointer into the document."""
    if pointer.startswith(SCHEMAS):
        name, _, rest = pointer[len(SCHEMAS) :].partition("/")
        return name, f"/{rest}" if rest else ""
    return pointer, ""


def _problem(file: str, pointer: str, message: str) -> Problem:
    name, inside = _split(pointer)
    return Problem(file, name, f"at {inside}: {message}" if inside else message)


def _names(value: Any) -> bool:
    """A non-empty string, or a non-empty list of non-empty strings."""
    if isinstance(value, list):
        return bool(value) and all(isinstance(v, str) and v.strip() for v in value)
    return isinstance(value, str) and bool(value.strip())


def mapping_problem(schema: Any) -> str | None:
    """Why a resource schema does not state its mapping, or None."""
    if not isinstance(schema, dict):
        return "is not an object"
    mapped = [key for key in ("x-fhir", "x-omop") if key in schema]
    for key in mapped:
        if not _names(schema[key]):
            return f"{key} must be a non-empty string or list of strings"
    if "x-mapping" not in schema:
        return None if mapped else "has none of x-fhir, x-omop, x-mapping: none"
    if schema["x-mapping"] != "none":
        return "x-mapping accepts only the value none"
    return f"states x-mapping: none and {mapped[0]} together" if mapped else None


def _resource_schemas(doc: dict[str, Any]) -> dict[str, Any]:
    components = doc.get("components")
    schemas = components.get("schemas") if isinstance(components, dict) else None
    return schemas if isinstance(schemas, dict) else {}


def _inline_objects(schema: Any, pointer: str) -> Iterator[tuple[str, Any]]:
    """The outermost object schemas of an inline schema, each with its pointer."""
    if not isinstance(schema, dict):
        return
    if describes_object(schema):
        yield pointer, schema
        return
    for child_pointer, child in _children(schema, pointer):
        yield from _inline_objects(child, child_pointer)


def mapping_problems(doc: dict[str, Any], file: str) -> list[Problem]:
    """Named schemas, and object schemas written inline, that state no mapping."""
    found = ((name, mapping_problem(s)) for name, s in _resource_schemas(doc).items())
    problems = [Problem(file, name, message) for name, message in found if message]
    for root, schema in _inline_schemas(doc, ""):
        for pointer, inline in _inline_objects(schema, root):
            message = mapping_problem(inline)
            if message:
                text = f"inline object schema {message}: {INLINE_ADVICE}"
                problems.append(_problem(file, pointer, text))
    return problems


def _inline_schemas(node: Any, pointer: str) -> Iterator[tuple[str, Any]]:
    """Each value of a `schema` key below node; examples are data, not schemas."""
    if isinstance(node, list):
        for index, child in enumerate(node):
            yield from _inline_schemas(child, f"{pointer}/{index}")
    if not isinstance(node, dict):
        return
    for key, child in node.items():
        place = f"{pointer}/{_escape(key)}"
        if key == "schema":
            yield place, child
        elif key not in EXAMPLE_KEYS and place != SCHEMAS.rstrip("/"):
            yield from _inline_schemas(child, place)


def schema_roots(doc: dict[str, Any]) -> Iterator[tuple[str, Any]]:
    """Each named schema and each inline `schema` anywhere else, with its pointer."""
    for name, schema in _resource_schemas(doc).items():
        yield SCHEMAS + _escape(name), schema
    yield from _inline_schemas(doc, "")


def _children(schema: dict[str, Any], pointer: str) -> Iterator[tuple[str, Any]]:
    properties = schema.get("properties")
    if isinstance(properties, dict):
        for name, child in properties.items():
            yield f"{pointer}/properties/{_escape(name)}", child
    if "items" in schema:
        yield f"{pointer}/items", schema["items"]
    if isinstance(schema.get("additionalProperties"), dict):
        yield f"{pointer}/additionalProperties", schema["additionalProperties"]
    for key in ("oneOf", "anyOf"):
        if isinstance(schema.get(key), list):
            for index, child in enumerate(schema[key]):
                yield f"{pointer}/{key}/{index}", child


def _schema_nodes(schema: Any, pointer: str) -> Iterator[tuple[str, Any]]:
    yield pointer, schema
    if isinstance(schema, dict):
        for child_pointer, child in _children(schema, pointer):
            yield from _schema_nodes(child, child_pointer)


def _all_schema_nodes(doc: dict[str, Any]) -> Iterator[tuple[str, Any]]:
    for root, schema in schema_roots(doc):
        yield from _schema_nodes(schema, root)


def _entries(node: Any, pointer: str) -> Iterator[tuple[str, Any]]:
    if isinstance(node, dict):
        for key, child in node.items():
            yield f"{pointer}/{_escape(key)}", child


def _response_nodes(doc: dict[str, Any]) -> Iterator[tuple[str, Any]]:
    """Each response of each operation and of `components.responses`."""
    components = doc.get("components")
    if isinstance(components, dict):
        yield from _entries(components.get("responses"), "/components/responses")
    for path, item in _entries(doc.get("paths"), "/paths"):
        for place, operation in _entries(item, path):
            if place.rsplit("/", 1)[1] in METHODS and isinstance(operation, dict):
                yield from _entries(operation.get("responses"), f"{place}/responses")


def _ref_problem(doc: dict[str, Any], ref: Any, section: str) -> str | None:
    """Why a `$ref` is wrong, or None; section is the `components` part it must name."""
    if not isinstance(ref, str):
        return "$ref is not a string"
    try:
        target = resolve(doc, ref)
    except LookupError as exc:
        return str(exc)
    prefix = f"#/components/{section}/"
    if section and not (ref.startswith(prefix) and "/" not in ref[len(prefix) :]):
        return f"$ref {ref!r} does not name an entry of components.{section}"
    if not isinstance(target, dict):
        return f"$ref {ref!r} does not point to an object"
    if section == "responses" and "$ref" in target:
        return f"$ref {ref!r} points to another $ref, not to the response itself"
    return None


def _outside_schemas(node: Any, pointer: str) -> Iterator[tuple[str, Any]]:
    """Each object that is neither in a schema nor in example data, with its pointer."""
    if isinstance(node, list):
        for index, child in enumerate(node):
            yield from _outside_schemas(child, f"{pointer}/{index}")
    if not isinstance(node, dict):
        return
    yield pointer, node
    for key, child in node.items():
        place = f"{pointer}/{_escape(key)}"
        skipped = key == "schema" or key in EXAMPLE_KEYS
        if not skipped and place != SCHEMAS.rstrip("/"):
            yield from _outside_schemas(child, place)


def _references(doc: dict[str, Any]) -> Iterator[tuple[str, Any, str]]:
    """Each `$ref` in a place that holds a reference: (pointer, value, section).

    A schema node reads `$ref` as a reference; `properties` maps (a property may be
    named `$ref`) and the data under `enum`, `const`, `default`, `example` and
    `examples` are not schema nodes, so a `$ref` key there is not a reference.
    """
    responses = {pointer for pointer, _ in _response_nodes(doc)}
    for pointer, node in _outside_schemas(doc, ""):
        if "$ref" in node:
            yield pointer, node["$ref"], "responses" if pointer in responses else ""
    for pointer, node in _all_schema_nodes(doc):
        if isinstance(node, dict) and "$ref" in node:
            yield pointer, node["$ref"], "schemas"


def ref_problems(doc: dict[str, Any], file: str) -> list[Problem]:
    found = (
        (p, _ref_problem(doc, ref, section)) for p, ref, section in _references(doc)
    )
    return [_problem(file, pointer, message) for pointer, message in found if message]


def _direct_refs(schema: Any) -> Iterator[str]:
    """Names of the schemas a value is checked against at this same place."""
    if not isinstance(schema, dict):
        return
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith("#" + SCHEMAS):
        yield _unescape(ref[len(SCHEMAS) + 1 :])
    for key in ("oneOf", "anyOf"):
        if isinstance(schema.get(key), list):
            for alternative in schema[key]:
                yield from _direct_refs(alternative)


def _reached(edges: dict[str, set[str]], start: str) -> set[str]:
    reached: set[str] = set()
    todo = list(edges[start])
    while todo:
        name = todo.pop()
        if name not in reached:
            reached.add(name)
            todo.extend(edges.get(name, ()))
    return reached


def loop_problems(doc: dict[str, Any], file: str) -> list[Problem]:
    """Schemas that refer to themselves with no property or item in between."""
    schemas = _resource_schemas(doc)
    edges = {name: set(_direct_refs(schema)) for name, schema in schemas.items()}
    message = "$ref loop: the schema refers to itself with no property or item between"
    return [
        Problem(file, name, message)
        for name in schemas
        if name in _reached(edges, name)
    ]


def describes_object(schema: dict[str, Any]) -> bool:
    declared = schema.get("type", [])
    types = declared if isinstance(declared, list) else [declared]
    return "object" in types or bool(OBJECT_KEYWORDS & set(schema))


def _combination_problems(schema: dict[str, Any]) -> Iterator[str]:
    combined = [key for key in COMBINERS if key in schema]
    if combined and describes_object(schema):
        yield (
            f"{combined[0]} is combined with type object, properties, required or "
            "additionalProperties: write them in the referenced schema or in each "
            "alternative"
        )


def _keyword_problems(schema: dict[str, Any]) -> Iterator[str]:
    if "nullable" in schema:
        yield 'nullable is not OpenAPI 3.1: write "type": ["<type>", "null"]'
    for key in sorted(set(schema) - VALIDATED - DESCRIPTIVE - {"nullable"}):
        if not key.startswith("x-"):
            yield f"keyword {key} is not validated by the contract tests"


def _shape_problems(schema: dict[str, Any]) -> Iterator[str]:
    declared = schema.get("type", [])
    types = declared if isinstance(declared, list) else [declared]
    if not all(isinstance(t, str) and t in TYPES for t in types):
        yield f"type {declared!r} is not a JSON Schema type"
    if not isinstance(schema.get("properties", {}), dict):
        yield "properties is not an object"
    required = schema.get("required", [])
    if not isinstance(required, list) or not all(isinstance(r, str) for r in required):
        yield "required is not a list of property names"
    for key in ("enum", "oneOf", "anyOf"):
        if key in schema and not (isinstance(schema[key], list) and schema[key]):
            yield f"{key} is not a non-empty list"
    if not isinstance(schema.get("additionalProperties", True), bool | dict):
        yield "additionalProperties is neither true, false nor a schema"


def _coded_problems(schema: dict[str, Any]) -> Iterator[str]:
    coded = schema.get("x-coded", False)
    if not isinstance(coded, bool):
        yield "x-coded must be true or false"
    elif coded and not _names(schema.get("x-code-system")):
        yield "coded field (x-coded: true) without its code system (x-code-system)"
    elif not coded and "x-code-system" in schema:
        yield "x-code-system without x-coded: true"


SCHEMA_CHECKS = (
    _keyword_problems,
    _shape_problems,
    _combination_problems,
    _coded_problems,
)


def schema_problems(doc: dict[str, Any], file: str) -> list[Problem]:
    problems: list[Problem] = []
    for pointer, node in _all_schema_nodes(doc):
        if not isinstance(node, dict):
            problems.append(_problem(file, pointer, "is not a schema object"))
            continue
        for check in SCHEMA_CHECKS:
            problems.extend(_problem(file, pointer, m) for m in check(node))
    return problems


def check_document(doc: dict[str, Any], file: str) -> list[Problem]:
    return [
        *ref_problems(doc, file),
        *loop_problems(doc, file),
        *mapping_problems(doc, file),
        *schema_problems(doc, file),
    ]


def display(path: Path) -> str:
    resolved = path.resolve()
    return str(resolved.relative_to(ROOT) if resolved.is_relative_to(ROOT) else path)


def check_file(path: Path) -> list[Problem]:
    file = display(path)
    try:
        doc = load(path)
    except ContractError as exc:
        return [Problem(file, "", str(exc))]
    return check_document(doc, file)


def discover(root: Path) -> tuple[list[Path], list[Problem]]:
    """The `api.json` of each module directory under root, and layout problems."""
    if not root.is_dir():
        return [], []
    files: list[Path] = []
    problems: list[Problem] = []
    for path in sorted(p for p in root.rglob("*") if p.suffix in YAML_SUFFIXES):
        problems.append(
            Problem(display(path), "", "YAML is not read: write the contract as JSON")
        )
    for module in sorted(p for p in root.iterdir() if p.is_dir()):
        contract = module / CONTRACT_NAME
        if contract.is_file():
            files.append(contract)
        else:
            problems.append(Problem(display(module), "", f"has no {CONTRACT_NAME}"))
    return files, problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check the module API contracts.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args(argv)
    files, problems = (args.files, []) if args.files else discover(args.root)
    for path in files:
        problems.extend(check_file(path))
    for problem in problems:
        print(problem.line())
    print(f"contract check: {len(files)} contract(s), {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

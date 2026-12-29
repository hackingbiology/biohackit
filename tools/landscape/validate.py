# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Validate the software landscape dataset (data/landscape) with the standard library only.

Each entry `entries/<segment>/<id>.json` is checked against `schema/entry.schema.json`, which is
read at run time and stays the single source of the rules. The schema says, among other things,
that every value other than `unknown` carries `url`, `fetched` and `quote`. On top of the schema:

- every key of `features` is the id of a feature node of `taxonomy.json`;
- an entry id is unique in the dataset and the file is named `<id>.json`;
- the folder is one of the fixed segments and equals the entry's `segment`;
- in a list facet, `unknown` stands alone;
- a `quote` or a `value` of a facet or a feature cell is not made only of white space;
- a JSON object does not repeat a key.

Only the JSON Schema keywords used by the entry schema are implemented. A schema that uses any
other keyword, type, format or `$ref` form stops the run (exit 2) instead of being half checked.
Exit codes: 0 valid (also with no entries), 1 findings, 2 the validator could not run.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterator, Sequence
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET = ROOT / "data" / "landscape"

Path_ = tuple[str, ...]
Problem = tuple[Path_, str]
Schema = dict[str, object]

ANNOTATIONS = frozenset({"$schema", "$id", "title", "description"})
SUBSCHEMA_MAPS = ("properties", "$defs")
SUBSCHEMA_LISTS = ("allOf",)
SUBSCHEMAS = (
    "items",
    "propertyNames",
    "not",
    "if",
    "then",
    "else",
    "additionalProperties",
)
TYPES: dict[str, type] = {"object": dict, "array": list, "string": str}
ARGUMENT_TYPES: dict[str, type | tuple[type, ...]] = {
    "enum": list,
    "required": list,
    "allOf": list,
    "properties": dict,
    "$defs": dict,
    "minLength": int,
    "minItems": int,
    "uniqueItems": bool,
    "items": dict,
    "propertyNames": dict,
    "not": dict,
    "if": dict,
    "then": dict,
    "else": dict,
    "additionalProperties": (dict, bool),
}
REF_PREFIX = "#/$defs/"
LIST_FACETS = ("hosting_model", "data_types", "standards_supported")
UNKNOWN = "unknown"
BLANK_CHECKED = ("quote", "value")


class CannotRun(Exception):
    """The schema or the taxonomy is missing, unreadable or beyond what this validator covers."""


def no_repeated_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    keys = [key for key, _ in pairs]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise ValueError(f"repeated key(s): {', '.join(repeated)}")
    return dict(pairs)


def load_json(path: Path) -> object:
    """Parse a UTF-8 JSON file; raises OSError or ValueError (bad JSON, bad UTF-8, repeated key)."""
    return json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=no_repeated_keys
    )


def same(left: object, right: object) -> bool:
    """JSON equality: `True` is not `1`, key order does not matter."""
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def compile_pattern(pattern: str) -> re.Pattern[str]:
    """A trailing `$` must not match before a final newline, as it would in Python."""
    if pattern.endswith("$") and not pattern.endswith("\\$"):
        pattern = pattern[:-1] + "\\Z"
    return re.compile(pattern)


def is_uri(text: str) -> bool:
    if any(ch.isspace() for ch in text):
        return False
    try:
        parts = urlsplit(text)
    except ValueError:
        return False
    return bool(parts.scheme and parts.netloc)


def is_date(text: str) -> bool:
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


FORMATS: dict[str, Callable[[str], bool]] = {"uri": is_uri, "date": is_date}


def describe_not(schema: Schema) -> str:
    required = schema.get("required")
    if set(schema) == {"required"} and isinstance(required, list):
        return f"{', '.join(repr(name) for name in required)} is not allowed here"
    return f"must not match {json.dumps(schema, sort_keys=True)}"


class SchemaChecker:
    """Checks a value against the subset of JSON Schema draft 2020-12 the entry schema uses."""

    def __init__(self, schema: Schema) -> None:
        defs = schema.get("$defs", {})
        if not isinstance(defs, dict):
            raise CannotRun("schema: $defs is not an object")
        self.root = schema
        self.defs: dict[str, object] = defs
        self.keywords: dict[
            str, Callable[[object, object, Schema, Path_], list[Problem]]
        ] = {
            "$ref": self._ref,
            "type": self._type,
            "enum": self._enum,
            "const": self._const,
            "minLength": self._min_length,
            "pattern": self._pattern,
            "format": self._format,
            "required": self._required,
            "properties": self._properties,
            "additionalProperties": self._additional_properties,
            "propertyNames": self._property_names,
            "items": self._items,
            "minItems": self._min_items,
            "uniqueItems": self._unique_items,
            "allOf": self._all_of,
            "not": self._not,
            "if": self._if,
        }
        self._check_supported(schema, "#")

    def check(
        self, value: object, schema: Schema | None = None, path: Path_ = ()
    ) -> list[Problem]:
        schema = self.root if schema is None else schema
        problems: list[Problem] = []
        for keyword, argument in schema.items():
            handler = self.keywords.get(keyword)
            if handler is not None:
                problems += handler(value, argument, schema, path)
        return problems

    # --- the schema itself -------------------------------------------------------------------

    def _check_supported(self, schema: object, where: str) -> None:
        if not isinstance(schema, dict):
            raise CannotRun(f"schema {where}: a schema must be an object")
        supported = set(self.keywords) | ANNOTATIONS | {"$defs", "then", "else"}
        for keyword, argument in schema.items():
            if keyword not in supported:
                raise CannotRun(f"schema {where}: keyword '{keyword}' is not supported")
            self._check_argument(keyword, argument, f"{where}/{keyword}")

    def _check_argument(self, keyword: str, argument: object, where: str) -> None:
        wanted = ARGUMENT_TYPES.get(keyword)
        if wanted is not None and not isinstance(argument, wanted):
            raise CannotRun(f"schema {where}: unexpected value")
        if keyword in ("type", "format") and not isinstance(argument, str):
            raise CannotRun(f"schema {where}: {keyword} {argument!r} is not supported")
        if keyword == "type" and argument not in TYPES:
            raise CannotRun(f"schema {where}: type {argument!r} is not supported")
        if keyword == "format" and argument not in FORMATS:
            raise CannotRun(f"schema {where}: format {argument!r} is not supported")
        if keyword == "$ref":
            self._resolve(argument)
        if keyword == "pattern":
            self._compile(argument, where)
        for child, child_where in self._children(keyword, argument, where):
            self._check_supported(child, child_where)

    def _children(
        self, keyword: str, argument: object, where: str
    ) -> Iterator[tuple[object, str]]:
        if keyword in SUBSCHEMA_MAPS and isinstance(argument, dict):
            yield from ((child, f"{where}/{name}") for name, child in argument.items())
        elif keyword in SUBSCHEMA_LISTS and isinstance(argument, list):
            yield from (
                (child, f"{where}/{index}") for index, child in enumerate(argument)
            )
        elif keyword in SUBSCHEMAS and not isinstance(argument, bool):
            yield argument, where

    def _compile(self, pattern: object, where: str) -> re.Pattern[str]:
        if not isinstance(pattern, str):
            raise CannotRun(f"schema {where}: pattern is not a string")
        try:
            return compile_pattern(pattern)
        except re.error as exc:
            raise CannotRun(f"schema {where}: pattern does not compile: {exc}") from exc

    def _resolve(self, ref: object) -> Schema:
        if not isinstance(ref, str) or not ref.startswith(REF_PREFIX):
            raise CannotRun(
                f"schema: $ref {ref!r} is not supported (only {REF_PREFIX}<name>)"
            )
        target = self.defs.get(ref[len(REF_PREFIX) :])
        if not isinstance(target, dict):
            raise CannotRun(f"schema: $ref {ref!r} does not resolve")
        return target

    # --- keywords ----------------------------------------------------------------------------

    def _ref(
        self, value: object, ref: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        return self.check(value, self._resolve(ref), path)

    def _type(
        self, value: object, name: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        if isinstance(value, TYPES[str(name)]):
            return []
        return [(path, f"must be of type {name}")]

    def _enum(
        self, value: object, allowed: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(allowed, list)
        if any(same(value, option) for option in allowed):
            return []
        options = ", ".join(json.dumps(option) for option in allowed)
        return [(path, f"value {json.dumps(value)} is not one of {options}")]

    def _const(
        self, value: object, wanted: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        return [] if same(value, wanted) else [(path, f"must be {json.dumps(wanted)}")]

    def _min_length(
        self, value: object, minimum: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(minimum, int)
        if isinstance(value, str) and len(value) < minimum:
            return [(path, f"must have at least {minimum} character(s)")]
        return []

    def _pattern(
        self, value: object, pattern: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        if isinstance(value, str) and not self._compile(pattern, "pattern").search(
            value
        ):
            return [(path, f"{json.dumps(value)} does not match the pattern {pattern}")]
        return []

    def _format(
        self, value: object, name: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        if isinstance(value, str) and not FORMATS[str(name)](value):
            return [(path, f"{json.dumps(value)} is not a valid {name}")]
        return []

    def _required(
        self, value: object, names: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(names, list)
        if not isinstance(value, dict):
            return []
        return [(path, f"missing '{name}'") for name in names if name not in value]

    def _properties(
        self, value: object, properties: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(properties, dict)
        if not isinstance(value, dict):
            return []
        problems: list[Problem] = []
        for name, subschema in properties.items():
            if name in value:
                problems += self.check(value[name], subschema, (*path, name))
        return problems

    def _additional_properties(
        self, value: object, rule: object, schema: Schema, path: Path_
    ) -> list[Problem]:
        declared = schema.get("properties", {})
        assert isinstance(declared, dict)
        if not isinstance(value, dict) or rule is True:
            return []
        problems: list[Problem] = []
        for name in value:
            if name in declared:
                continue
            if isinstance(rule, dict):
                problems += self.check(value[name], rule, (*path, name))
            else:
                problems.append((path, f"property '{name}' is not allowed"))
        return problems

    def _property_names(
        self, value: object, subschema: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(subschema, dict)
        if not isinstance(value, dict):
            return []
        problems: list[Problem] = []
        for name in value:
            problems += [
                (where, f"property name: {text}")
                for where, text in self.check(name, subschema, (*path, name))
            ]
        return problems

    def _items(
        self, value: object, subschema: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(subschema, dict)
        if not isinstance(value, list):
            return []
        problems: list[Problem] = []
        for index, item in enumerate(value):
            problems += self.check(item, subschema, (*path, str(index)))
        return problems

    def _min_items(
        self, value: object, minimum: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(minimum, int)
        if isinstance(value, list) and len(value) < minimum:
            return [(path, f"must have at least {minimum} item(s)")]
        return []

    def _unique_items(
        self, value: object, wanted: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        if wanted is not True or not isinstance(value, list):
            return []
        seen = {json.dumps(item, sort_keys=True) for item in value}
        return [] if len(seen) == len(value) else [(path, "items must be unique")]

    def _all_of(
        self, value: object, subschemas: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(subschemas, list)
        problems: list[Problem] = []
        for subschema in subschemas:
            problems += self.check(value, subschema, path)
        return problems

    def _not(
        self, value: object, subschema: object, _schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(subschema, dict)
        return (
            []
            if self.check(value, subschema, path)
            else [(path, describe_not(subschema))]
        )

    def _if(
        self, value: object, condition: object, schema: Schema, path: Path_
    ) -> list[Problem]:
        assert isinstance(condition, dict)
        branch = schema.get("else" if self.check(value, condition, path) else "then")
        return self.check(value, branch, path) if isinstance(branch, dict) else []


# --- the dataset -----------------------------------------------------------------------------


def load_required(path: Path, what: str) -> dict[str, object]:
    try:
        data = load_json(path)
    except (OSError, ValueError) as exc:
        raise CannotRun(f"{what} {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise CannotRun(f"{what} {path}: not a JSON object")
    return data


def taxonomy_levels(taxonomy: dict[str, object]) -> dict[str, str]:
    """Node id -> level (`domain`, `capability` or `feature`)."""
    nodes = taxonomy.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        raise CannotRun("taxonomy: no `nodes` list")
    levels: dict[str, str] = {}
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str):
            raise CannotRun("taxonomy: a node has no string `id`")
        if not isinstance(node.get("level"), str):
            raise CannotRun(f"taxonomy: node '{node['id']}' has no string `level`")
        levels[node["id"]] = node["level"]
    return levels


def fixed_segments(schema: Schema) -> list[str]:
    """The fixed folder list: the `segment` enum of the entry schema (data/landscape/README.md)."""
    properties = schema.get("properties")
    segment = properties.get("segment") if isinstance(properties, dict) else None
    names = segment.get("enum") if isinstance(segment, dict) else None
    if (
        not isinstance(names, list)
        or not names
        or not all(isinstance(n, str) for n in names)
    ):
        raise CannotRun("schema: properties.segment.enum is not a list of folder names")
    return names


def locate(path: Path_) -> str:
    """`features.<id>.url` reads as `feature '<id>': url`, so a finding names the feature."""
    if len(path) >= 2 and path[0] == "features":
        return ": ".join(
            [f"feature '{path[1]}'", *([".".join(path[2:])] if path[2:] else [])]
        )
    return ".".join(path) if path else "entry"


def feature_problems(entry: dict[str, object], levels: dict[str, str]) -> list[str]:
    features = entry.get("features")
    if not isinstance(features, dict):
        return []
    problems: list[str] = []
    for feature_id in features:
        level = levels.get(feature_id)
        if level is None:
            problems.append(f"feature '{feature_id}': id is not in taxonomy.json")
        elif level != "feature":
            problems.append(
                f"feature '{feature_id}': id is a {level} in taxonomy.json, not a feature"
            )
    return problems


def list_facet_problems(entry: dict[str, object]) -> list[str]:
    facets = entry.get("facets")
    if not isinstance(facets, dict):
        return []
    problems: list[str] = []
    for name in LIST_FACETS:
        items = facets.get(name)
        if not isinstance(items, list) or len(items) < 2:
            continue
        if any(
            isinstance(item, dict) and item.get("value") == UNKNOWN for item in items
        ):
            problems.append(
                f"facets.{name}: `{UNKNOWN}` must be the only item of the list"
            )
    return problems


def blank_text_problems(node: object, path: Path_ = ()) -> list[str]:
    """A `quote` or a `value` made only of white space is no evidence and no value."""
    if isinstance(node, list):
        return [
            problem
            for index, item in enumerate(node)
            for problem in blank_text_problems(item, (*path, str(index)))
        ]
    if not isinstance(node, dict):
        return []
    problems: list[str] = []
    for key, child in node.items():
        if (
            key in BLANK_CHECKED
            and isinstance(child, str)
            and child
            and not child.strip()
        ):
            problems.append(f"{locate((*path, key))}: must not be blank")
        else:
            problems += blank_text_problems(child, (*path, key))
    return problems


def placement_problems(
    entry: dict[str, object], file: Path, segments: Sequence[str]
) -> list[str]:
    problems: list[str] = []
    folder = file.parent.name
    entry_id, segment = entry.get("id"), entry.get("segment")
    if folder not in segments:
        problems.append(f"folder '{folder}' is not one of the fixed segment folders")
    if isinstance(segment, str) and segment != folder:
        problems.append(f"segment '{segment}' does not match its folder '{folder}'")
    if isinstance(entry_id, str) and file.name != f"{entry_id}.json":
        problems.append(f"the file must be named '{entry_id}.json'")
    return problems


def entry_files(entries_dir: Path) -> tuple[list[Path], list[str]]:
    """Entry files in a stable order, and a finding for anything else found under entries/."""
    files: list[Path] = []
    findings: list[str] = []
    if not entries_dir.is_dir():
        return files, findings
    for folder in sorted(entries_dir.iterdir()):
        if not folder.is_dir():
            findings.append(
                f"{folder.name}: an entry file must be inside a segment folder"
            )
            continue
        for item in sorted(folder.iterdir()):
            if item.is_file() and item.suffix == ".json":
                files.append(item)
            else:
                findings.append(
                    f"{folder.name}/{item.name}: a segment folder holds only <id>.json files"
                )
    return files, findings


class Dataset:
    def __init__(self, dataset: Path) -> None:
        schema = load_required(dataset / "schema" / "entry.schema.json", "schema")
        self.checker = SchemaChecker(schema)
        self.segments = fixed_segments(schema)
        self.levels = taxonomy_levels(
            load_required(dataset / "taxonomy.json", "taxonomy")
        )
        self.entries_dir = dataset / "entries"
        self.seen_ids: dict[str, str] = {}

    def validate(self) -> tuple[int, list[str]]:
        """Number of entry files read, and the findings."""
        files, findings = entry_files(self.entries_dir)
        for file in files:
            findings += self.check_file(file)
        return len(files), findings

    def check_file(self, file: Path) -> list[str]:
        name = f"{file.parent.name}/{file.name}"
        try:
            entry = load_json(file)
        except (OSError, ValueError) as exc:
            return [f"{name}: not readable as JSON: {exc}"]
        entry_id = entry.get("id") if isinstance(entry, dict) else None
        label = f"{name}: entry '{entry_id}'" if isinstance(entry_id, str) else name
        problems = [
            f"{locate(path)}: {text}" for path, text in self.checker.check(entry)
        ]
        if isinstance(entry, dict):
            problems += feature_problems(entry, self.levels)
            problems += list_facet_problems(entry)
            problems += blank_text_problems(
                {key: entry.get(key) for key in ("facets", "features")}
            )
            problems += placement_problems(entry, file, self.segments)
        if isinstance(entry_id, str):
            problems += self.duplicate_problem(entry_id, name)
        return [f"{label}: {problem}" for problem in problems]

    def duplicate_problem(self, entry_id: str, name: str) -> list[str]:
        first = self.seen_ids.setdefault(entry_id, name)
        return [] if first == name else [f"duplicate entry id, already used by {first}"]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="dataset folder holding taxonomy.json, schema/ and entries/ (default: data/landscape)",
    )
    args = parser.parse_args(argv)
    try:
        count, findings = Dataset(args.dataset).validate()
    except CannotRun as exc:
        print(f"landscape: cannot run: {exc}", file=sys.stderr)
        return 2
    for finding in findings:
        print(f"landscape: {finding}")
    print(f"landscape: {count} entry file(s), {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

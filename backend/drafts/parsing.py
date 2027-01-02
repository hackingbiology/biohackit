# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Strict parser of the format `biohackit-draft/1` (skills/biohackit/SKILL.md).

It reads text and returns lines of text: no number is converted, no field is completed.
The first problem stops it, with a code and the place in the block.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from .models import LineKind, Origin

FORMAT = "biohackit-draft/1"
MAX_RESULTS = 50  # ai-chat-design.md, section 6
# Parameters of the code (Q2899, Q2900, Q3198), not cited limits.
MAX_BLOCK_BYTES = 65_536
MAX_ITEMS = 50
MAX_LINES = 500
MAX_TEXT = 200
MAX_LONG_TEXT = 1000
ACTIONS = ("add", "change", "stop")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}(-[0-9]{2})?")

Values = dict[str, Any]
Cleaner = Callable[[Any, str], Any]


class DraftError(Exception):
    """The block or the correction is refused; `path` is the place of the problem."""

    def __init__(self, code: str, path: str = "") -> None:
        super().__init__(code, path)
        self.code = code
        self.path = path


@dataclass(frozen=True)
class ParsedLine:
    kind: LineKind
    values: Values
    origin: str
    parent: int | None = None  # index of the parent in the list of lines


@dataclass(frozen=True)
class ParsedDraft:
    lines: list[ParsedLine]
    missing: list[str]


def _storable(value: str) -> bool:
    """False for NUL and for half of a surrogate pair: no database keeps them."""
    return "\x00" not in value and not any("\ud800" <= c <= "\udfff" for c in value)


def _shown(key: str) -> str:
    """A key of the sender, safe and short enough to be named in an answer."""
    return key[:60].encode("ascii", "backslashreplace").decode("ascii")


def _limited(maximum: int) -> Cleaner:
    def clean(value: Any, path: str) -> str:
        if value is None:
            return ""
        if not isinstance(value, str):
            raise DraftError("not_text", path)
        if not _storable(value):
            raise DraftError("bad_text", path)
        if len(value) > maximum:
            raise DraftError("too_long", path)
        return value

    return clean


_text = _limited(MAX_TEXT)
_long_text = _limited(MAX_LONG_TEXT)


def _year(value: Any, path: str) -> str:
    """A whole number is taken too: writing it as text loses nothing (Q2903)."""
    whole = isinstance(value, int) and not isinstance(value, bool)
    return str(_text(str(value) if whole else value, path))


def _date(value: Any, path: str) -> str:
    text = str(_text(value, path))
    if not text:
        return ""
    if not DATE.fullmatch(text):
        raise DraftError("bad_date", path)
    try:
        date.fromisoformat(text if len(text) == 10 else f"{text}-01")
    except ValueError:
        raise DraftError("bad_date", path) from None
    return text


def _one_of(options: tuple[str, ...]) -> Cleaner:
    def clean(value: Any, path: str) -> str:
        if not isinstance(value, str) or value not in options:
            raise DraftError("not_in_list", path)
        return value

    return clean


_origin = _one_of(tuple(Origin.values))


def _yes_no(value: Any, path: str) -> bool | None:
    if value is not None and not isinstance(value, bool):
        raise DraftError("not_yes_no", path)
    return value


TAKEN: dict[str, Cleaner] = {
    "amount": _text,
    "unit": _text,
    "times": _text,
    "since": _date,
    "until": _date,
    "still_taking": _yes_no,
}
PRODUCT: dict[str, Cleaner] = {
    "action": _one_of(ACTIONS),
    "brand": _text,
    "product": _text,
    "barcode": _text,
    "note": _long_text,
}
FIELDS: dict[str, dict[str, Cleaner]] = {
    LineKind.PROFILE: {
        "sex": _text,
        "birth_year": _year,
        "height": _text,
        "height_unit": _text,
        "weight": _text,
        "weight_unit": _text,
    },
    LineKind.INTAKE: {**PRODUCT, **TAKEN},
    LineKind.INGREDIENT: {
        "name": _text,
        "amount": _text,
        "unit": _text,
        "per": _text,
    },
    LineKind.LAB_REPORT: {"sample_date": _date, "laboratory": _text},
    LineKind.LAB_RESULT: {
        "name": _text,
        "value": _text,
        "unit": _text,
        "range_as_printed": _long_text,
    },
}


def read_object(raw: Any, path: str, keys: set[str]) -> dict[str, Any]:
    """`raw` as an object that has no key outside `keys`."""
    if not isinstance(raw, dict):
        raise DraftError("not_an_object", path)
    for key in raw:
        if key not in keys:
            raise DraftError("unknown_key", f"{path}.{_shown(key)}".lstrip("."))
    return raw


def _items(raw: Any, path: str, maximum: int = MAX_ITEMS) -> list[tuple[Any, str]]:
    """The items of a list, each with its place; a section left out is an empty list."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise DraftError("not_a_list", path)
    if len(raw) > maximum:
        raise DraftError("too_many", path)
    return [(item, f"{path}[{index}]") for index, item in enumerate(raw)]


def _clean(raw: dict[str, Any], path: str, fields: dict[str, Cleaner]) -> Values:
    return {
        name: clean(raw.get(name), f"{path}.{name}") for name, clean in fields.items()
    }


def _with_origin(
    kind: LineKind, raw: Any, path: str, parent: int | None = None
) -> ParsedLine:
    """An ingredient or a result: its fields and its own origin."""
    fields = FIELDS[kind]
    found = read_object(raw, path, {*fields, "origin"})
    origin = _origin(found.get("origin"), f"{path}.origin")
    return ParsedLine(kind, _clean(found, path, fields), origin, parent)


def _profile(raw: Any) -> list[ParsedLine]:
    if raw is None:
        return []
    fields = FIELDS[LineKind.PROFILE]
    values = _clean(read_object(raw, "profile", set(fields)), "profile", fields)
    return [ParsedLine(LineKind.PROFILE, values, "")] if any(values.values()) else []


def _taken(raw: Any, path: str) -> tuple[Values, str]:
    if raw is None:
        return _clean({}, path, TAKEN), ""
    found = read_object(raw, path, {*TAKEN, "origin"})
    return _clean(found, path, TAKEN), _origin(found.get("origin"), f"{path}.origin")


def _intake(raw: Any, path: str, index: int) -> list[ParsedLine]:
    found = read_object(raw, path, {*PRODUCT, "ingredients", "taken"})
    taken, origin = _taken(found.get("taken"), f"{path}.taken")
    values = {**_clean(found, path, PRODUCT), **taken}
    ingredients = _items(found.get("ingredients"), f"{path}.ingredients")
    return [
        ParsedLine(LineKind.INTAKE, values, origin),
        *(
            _with_origin(LineKind.INGREDIENT, i, place, index)
            for i, place in ingredients
        ),
    ]


def _report(raw: Any, path: str, index: int) -> list[ParsedLine]:
    fields = FIELDS[LineKind.LAB_REPORT]
    found = read_object(raw, path, {*fields, "results"})
    results = _items(found.get("results"), f"{path}.results", MAX_RESULTS)
    return [
        ParsedLine(LineKind.LAB_REPORT, _clean(found, path, fields), ""),
        *(_with_origin(LineKind.LAB_RESULT, r, place, index) for r, place in results),
    ]


def _no_repeated_key(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for key, value in pairs:
        if key in found:
            raise DraftError("repeated_key", _shown(key))
        found[key] = value
    return found


def _no_constant(name: str) -> None:
    raise ValueError(f"{name} is not JSON")


def _load(block: Any) -> Any:
    if not isinstance(block, str):
        raise DraftError("not_text", "block")
    if not _storable(block):
        raise DraftError("bad_text", "block")
    if len(block.encode()) > MAX_BLOCK_BYTES:
        raise DraftError("too_long", "block")
    try:
        return json.loads(
            block, object_pairs_hook=_no_repeated_key, parse_constant=_no_constant
        )
    except (ValueError, RecursionError):
        raise DraftError("not_json", "block") from None


def parse(block: Any) -> ParsedDraft:
    """The lines of a block, a parent always before its children."""
    keys = {"format", "profile", "intakes", "lab_reports", "missing"}
    raw = _load(block)
    if not isinstance(raw, dict) or raw.get("format") != FORMAT:
        raise DraftError("unknown_format", "format")
    found = read_object(raw, "", keys)
    lines = _profile(found.get("profile"))
    for item, path in _items(found.get("intakes"), "intakes"):
        lines += _intake(item, path, len(lines))
    for item, path in _items(found.get("lab_reports"), "lab_reports"):
        lines += _report(item, path, len(lines))
    if not lines:
        raise DraftError("empty")
    if len(lines) > MAX_LINES:
        raise DraftError("too_many_lines")
    missing = _items(found.get("missing"), "missing")
    return ParsedDraft(lines, [_long_text(text, path) for text, path in missing])


def parse_line_ids(raw: Any, path: str) -> list[int]:
    """Ids of lines, each written once. Whether they exist is not known here."""
    found: list[int] = []
    for value, place in _items(raw, path, MAX_LINES):
        if isinstance(value, bool) or not isinstance(value, int):
            raise DraftError("not_a_line", place)
        if value in found:
            raise DraftError("repeated_line", place)
        found.append(value)
    return found


def parse_marker(kind: str, raw: Any) -> str:
    """The code of the indicator chosen for a line: only a lab result has one."""
    if kind != LineKind.LAB_RESULT:
        raise DraftError("unknown_key", "loinc_code")
    return str(_text(raw, "loinc_code"))


def parse_correction(kind: str, raw: Any) -> Values:
    """The fields to change on a line, cleaned as in a block."""
    fields = FIELDS[kind]
    found = read_object(raw, "values", set(fields))
    if not found:
        raise DraftError("empty", "values")
    return {
        name: fields[name](value, f"values.{name}") for name, value in found.items()
    }

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The indicators and substances of the first release, and what each still lacks.

The lists are those of MVP1 design 2; the file is described in seed/README.md. Nothing
here reads the database: `seed_reference` passes what is stored. No gap is ever filled.
Why an analyte has no code is in a second file, `mvp1_left_out.json`.
"""

import json
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from terminology.seed_loader import SeedError

FIRST_SET_FILE = Path(__file__).resolve().parent / "data" / "mvp1_set.json"
LEFT_OUT_FILE = FIRST_SET_FILE.with_name("mvp1_left_out.json")
SUBSTANCE_KIND = "substance"

_FILE_KEYS = {"source", "indicators", "substances"}
_LEFT_OUT_KEYS = {"source", "otherwise", "analytes"}
_INDICATOR_KEYS = {"name", "area", "analytes", "reason"}
_ENTRY_KEYS = ("slug", "address", "checked_on")
_SUBSTANCE_KEYS = {"name", "group", *_ENTRY_KEYS, "reason", "first_slice"}


@dataclass(frozen=True)
class Indicator:
    name: str
    area: str
    analytes: tuple[str, ...]
    reason: str | None  # why there is no analyte


@dataclass(frozen=True)
class SetSubstance:
    name: str
    group: str
    slug: str | None
    address: str | None
    checked_on: date | None
    reason: str | None  # why there is no slug
    first_slice: bool


@dataclass(frozen=True)
class FirstSet:
    indicators: tuple[Indicator, ...]
    substances: tuple[SetSubstance, ...]

    @property
    def analytes(self) -> tuple[str, ...]:
        return tuple(a for i in self.indicators for a in i.analytes)


@dataclass(frozen=True)
class LeftOut:
    """Why an analyte is not loaded."""

    reasons: Mapping[str, str]
    otherwise: str  # for an analyte that nobody examined

    def reason(self, analyte: str) -> str:
        return self.reasons.get(analyte, self.otherwise)


@dataclass(frozen=True)
class StoredEntry:
    """What the report needs to know of a catalog entry."""

    live: bool
    kind: str
    linked: bool


@dataclass(frozen=True)
class GapReport:
    """A substance is in one of the four catalog groups at most: the first that applies."""

    first_set: FirstSet
    without_analytes: tuple[Indicator, ...]
    without_code: tuple[tuple[str, str], ...]  # analyte, reason
    without_entry: tuple[SetSubstance, ...]
    not_live: tuple[SetSubstance, ...]
    other_kind: tuple[tuple[SetSubstance, str], ...]
    without_link: tuple[SetSubstance, ...]
    without_rule: tuple[SetSubstance, ...]


# --- the file --------------------------------------------------------------- #


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value) and value == value.strip()


def _row_problem(row: Any, keys: set[str], texts: tuple[str, ...]) -> str | None:
    if not isinstance(row, dict):
        return "not an object"
    if set(row) != keys:
        return f"unknown or missing keys: {', '.join(sorted(set(row) ^ keys))}"
    for key in texts:
        if not _is_text(row[key]):
            return f"{key} must be a non-blank string"
    return None


def _reason_problem(row: dict[str, Any], *, needed: bool, what: str) -> str | None:
    if needed and not _is_text(row["reason"]):
        return f"reason must say why there is no {what}"
    if not needed and row["reason"] is not None:
        return f"reason must be null when there is {what}"
    return None


def _indicator(row: Any) -> Indicator | str:
    problem = _row_problem(row, _INDICATOR_KEYS, ("name", "area"))
    if problem:
        return problem
    analytes = row["analytes"]
    if not isinstance(analytes, list) or not all(_is_text(a) for a in analytes):
        return "analytes must be a list of non-blank strings"
    problem = _reason_problem(row, needed=not analytes, what="analytes")
    if problem:
        return problem
    return Indicator(row["name"], row["area"], tuple(analytes), row["reason"])


def _iso_day(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _substance(row: Any) -> SetSubstance | str:
    problem = _row_problem(row, _SUBSTANCE_KEYS, ("name", "group"))
    if problem:
        return problem
    if not isinstance(row["first_slice"], bool):
        return "first_slice must be true or false"
    given = [row[key] for key in _ENTRY_KEYS]
    has_entry = any(value is not None for value in given)
    if has_entry and not all(_is_text(value) for value in given):
        return "slug, address and checked_on are strings set together, or all null"
    problem = _reason_problem(row, needed=not has_entry, what="slug")
    if problem:
        return problem
    day = _iso_day(row["checked_on"]) if has_entry else None
    if has_entry and day is None:
        return "checked_on must be an ISO date"
    if has_entry and not row["address"].startswith("https://"):
        return "address must start with https://"
    return SetSubstance(**{**row, "checked_on": day})


def _repeated(values: Iterable[str]) -> str | None:
    seen: set[str] = set()
    for value in values:
        if value.casefold() in seen:
            return value
        seen.add(value.casefold())
    return None


def _parse_rows[T](
    data: dict[str, Any], key: str, parse: Callable[[Any], T | str], where: str
) -> tuple[T, ...]:
    if not isinstance(data[key], list):
        raise SeedError(f"{where}: {key} must be a list")
    parsed: list[T] = []
    for index, raw in enumerate(data[key]):
        row = parse(raw)
        if isinstance(row, str):
            raise SeedError(f"{where} {key} {index}: {row}")
        parsed.append(row)
    return tuple(parsed)


def _read_object(path: Path, keys: set[str], texts: tuple[str, ...]) -> dict[str, Any]:
    try:
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SeedError(f"{path.name}: cannot read JSON: {exc}") from exc
    problem = _row_problem(data, keys, texts)
    if problem:
        raise SeedError(f"{path.name}: {problem}")
    return data


def _left_out_row(row: Any) -> tuple[str, str] | str:
    problem = _row_problem(row, {"name", "reason"}, ("name", "reason"))
    return problem or (row["name"], row["reason"])


def read_left_out(path: Path, first_set: FirstSet) -> LeftOut:
    """The reasons, each for an analyte of the set; a SeedError names the file."""
    data = _read_object(path, _LEFT_OUT_KEYS, ("source", "otherwise"))
    rows = _parse_rows(data, "analytes", _left_out_row, path.name)
    twice = _repeated(name for name, _ in rows)
    if twice is not None:
        raise SeedError(f"{path.name}: analyte {twice!r} is there twice")
    for name, _ in rows:
        if name not in first_set.analytes:
            raise SeedError(f"{path.name}: analyte {name!r} is not in the first set")
    return LeftOut(dict(rows), data["otherwise"])


def read_first_set(path: Path) -> FirstSet:
    """The file, checked whole; a SeedError names the file and the row."""
    data = _read_object(path, _FILE_KEYS, ("source",))
    indicators = _parse_rows(data, "indicators", _indicator, path.name)
    substances = _parse_rows(data, "substances", _substance, path.name)
    for label, values in (
        ("indicator", [i.name for i in indicators]),
        ("analyte", [a for i in indicators for a in i.analytes]),
        ("substance", [s.name for s in substances]),
        ("slug", [s.slug for s in substances if s.slug]),
    ):
        twice = _repeated(values)
        if twice is not None:
            raise SeedError(f"{path.name}: {label} {twice!r} is there twice")
    return FirstSet(indicators, substances)


# --- the report ------------------------------------------------------------- #


def gap_report(
    first_set: FirstSet,
    entries: Mapping[str, StoredEntry],
    coded_analytes: Collection[str],
    left_out: LeftOut,
    slugs_with_rule: Collection[str],
) -> GapReport:
    """Compare the set with what is stored: catalog entries by slug, the analytes that
    have a verified code, why the others have none, and the slugs whose substance has a
    rule in use."""
    without_entry: list[SetSubstance] = []
    not_live: list[SetSubstance] = []
    other_kind: list[tuple[SetSubstance, str]] = []
    without_link: list[SetSubstance] = []
    for substance in first_set.substances:
        if substance.slug is None:
            without_entry.append(substance)
            continue
        entry = entries.get(substance.slug)
        if entry is None or not entry.live:
            not_live.append(substance)
        elif entry.kind != SUBSTANCE_KIND:
            other_kind.append((substance, entry.kind))
        elif not entry.linked:
            without_link.append(substance)
    return GapReport(
        first_set=first_set,
        without_analytes=tuple(i for i in first_set.indicators if not i.analytes),
        without_code=tuple(
            (a, left_out.reason(a))
            for a in first_set.analytes
            if a not in coded_analytes
        ),
        without_entry=tuple(without_entry),
        not_live=tuple(not_live),
        other_kind=tuple(other_kind),
        without_link=tuple(without_link),
        without_rule=tuple(
            s for s in first_set.substances if s.slug not in slugs_with_rule
        ),
    )


def _line(label: str, names: Collection[str]) -> str:
    return f"{label}: {len(names)}" + (f" ({'; '.join(names)})" if names else "")


def report_lines(report: GapReport) -> list[str]:
    """One line for each kind of gap; every line is there also when nothing is missing."""
    indicators, substances = report.first_set.indicators, report.first_set.substances
    return [
        f"first set: {len(indicators)} indicators, {len(substances)} substances",
        _line("first slice", [s.name for s in substances if s.first_slice]),
        _line(
            "indicators without analytes",
            [f"{i.name}: {i.reason}" for i in report.without_analytes],
        ),
        _line(
            "analytes without a verified code",
            [f"{name}: {reason}" for name, reason in report.without_code],
        ),
        _line(
            "substances without a catalog entry",
            [f"{s.name}: {s.reason}" for s in report.without_entry],
        ),
        _line(
            "substances whose entry is not live in this catalog",
            [s.name for s in report.not_live],
        ),
        _line(
            "substances whose entry is of another kind and cannot be linked",
            [f"{s.name}: {s.slug} is {kind}" for s, kind in report.other_kind],
        ),
        _line(
            "substances whose entry is not linked",
            [s.name for s in report.without_link],
        ),
        _line("substances without a rule", [s.name for s in report.without_rule]),
    ]

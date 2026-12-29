# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Whole-line lab-value recognizer (precision over recall).

Pure code: no database, no AI, no hard-coded analyte, unit, code or range. The
caller injects the analyte names and unit tokens it trusts.

A line (or, in a table row, every cell) is kept only when all of it is
``<known analyte> [:=]? <plain number> <known unit>`` plus optional closing
punctuation from ``.,;``. Anything else drops the whole line with a reason;
the line is never classified, cleaned or partly read.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from decimal import Decimal

REASON_NON_ASCII = "non-ascii"
REASON_NO_EXACT_MATCH = "no-exact-match"
REASON_AMBIGUOUS_ANALYTE = "ambiguous-analyte"
REASON_AMBIGUOUS_SUBSTANCE = "ambiguous-substance"

_LINE_SEPARATORS = re.compile(r"[\n\r]")
_CELL_SEPARATORS = re.compile(r"[|\t]")
_PLAIN_SPACE = " "


@dataclass(frozen=True)
class Accepted:
    analyte: str
    value: Decimal
    unit: str


@dataclass(frozen=True)
class Dropped:
    reason: str


@dataclass(frozen=True)
class TextResult:
    accepted: tuple[Accepted, ...]
    dropped: dict[str, int] = field(default_factory=dict)


def _alternation(tokens: Collection[str]) -> str:
    # Longest first so a multi-word name wins over a shorter prefix.
    ordered = sorted(tokens, key=lambda t: (-len(t), t))
    return "|".join(re.escape(t) for t in ordered)


def _build(analytes: Collection[str], units: Collection[str]) -> re.Pattern[str] | None:
    names = [a for a in analytes if a.strip(_PLAIN_SPACE)]
    unit_tokens = [u for u in units if u.strip(_PLAIN_SPACE)]
    if not names or not unit_tokens:
        return None
    return re.compile(
        # Atomic: the longest name that matches is final, no shorter fallback.
        r"(?P<analyte>(?>(?i:" + _alternation(names) + r")))"
        r"(?:[ ]*[:=][ ]*|[ ]+)"
        r"(?P<value>(?>\d+(?:\.\d+)?))"
        r"[ ]*"
        r"(?P<unit>" + _alternation(unit_tokens) + r")"
        r"[ ]*[.,;]?",
        re.ASCII,
    )


def _canonical_names(analytes: Collection[str]) -> dict[str, str | None]:
    """Map lowercase name to its one spelling; None when spellings collide."""
    canonical: dict[str, str | None] = {}
    for name in sorted(set(analytes)):
        key = name.lower()
        canonical[key] = None if key in canonical else name
    return canonical


def _recognize(
    line: str,
    pattern: re.Pattern[str] | None,
    canonical: dict[str, str | None],
) -> Accepted | Dropped:
    if not line.isascii():
        return Dropped(REASON_NON_ASCII)
    match = pattern.fullmatch(line.strip(_PLAIN_SPACE)) if pattern else None
    if match is None:
        return Dropped(REASON_NO_EXACT_MATCH)
    analyte = canonical[match["analyte"].lower()]
    if analyte is None:
        return Dropped(REASON_AMBIGUOUS_ANALYTE)
    return Accepted(
        analyte=analyte,
        value=Decimal(match["value"]),
        unit=match["unit"],
    )


def recognize_line(
    line: str, analytes: Collection[str], units: Collection[str]
) -> Accepted | Dropped:
    """Return the value of one line, or why the whole line was dropped."""
    return _recognize(line, _build(analytes, units), _canonical_names(analytes))


def _recognize_row[T](
    row: str, recognize: Callable[[str], T | Dropped]
) -> tuple[T, ...] | Dropped:
    """A row is its cells together: one unclean cell drops the whole row."""
    cells = [c for c in _CELL_SEPARATORS.split(row) if c.strip(_PLAIN_SPACE)]
    accepted: list[T] = []
    for cell in cells:
        result = recognize(cell)
        if isinstance(result, Dropped):
            return result
        accepted.append(result)
    return tuple(accepted)


def _scan[T](
    text: str, recognize: Callable[[str], T | Dropped]
) -> tuple[tuple[T, ...], dict[str, int]]:
    """Every row of ``text`` in order; drops are counted once per row."""
    accepted: list[T] = []
    dropped: dict[str, int] = {}
    for row in _LINE_SEPARATORS.split(text):
        result = _recognize_row(row, recognize)
        if isinstance(result, Dropped):
            dropped[result.reason] = dropped.get(result.reason, 0) + 1
        else:
            accepted.extend(result)
    return tuple(accepted), dropped


class Recognizer:
    """Compiles the analyte and unit sets once; reuse it for many texts."""

    def __init__(self, analytes: Collection[str], units: Collection[str]) -> None:
        self._pattern = _build(analytes, units)
        self._canonical = _canonical_names(analytes)

    def text(self, text: str) -> TextResult:
        """Recognize every line of ``text``; keeps order, counts drops.

        Text is split on newlines only. A line with ``|`` or a tab is a table
        row: it is kept only when every non-empty cell is clean, otherwise the
        whole row is dropped (once) with the reason of the first failing cell.
        """
        accepted, dropped = _scan(
            text, lambda cell: _recognize(cell, self._pattern, self._canonical)
        )
        return TextResult(accepted=accepted, dropped=dropped)


def recognize_text(
    text: str, analytes: Collection[str], units: Collection[str]
) -> TextResult:
    """One-shot form of :meth:`Recognizer.text`."""
    return Recognizer(analytes, units).text(text)


# --- therapy lines (x05 a3c1) -------------------------------------------------


@dataclass(frozen=True)
class TherapyAccepted:
    substance: str
    dose: Decimal
    unit: str
    frequency: str  # the closed-list token, lowercase


@dataclass(frozen=True)
class TherapyTextResult:
    accepted: tuple[TherapyAccepted, ...]
    dropped: dict[str, int] = field(default_factory=dict)


def _build_therapy(
    substances: Collection[str], units: Collection[str], frequencies: Collection[str]
) -> re.Pattern[str] | None:
    names = [n for n in substances if n.strip(_PLAIN_SPACE)]
    unit_tokens = [u for u in units if u.strip(_PLAIN_SPACE)]
    freq_tokens = [f.lower() for f in frequencies if f.strip(_PLAIN_SPACE)]
    if not (names and unit_tokens and freq_tokens):
        return None
    return re.compile(
        r"(?P<substance>(?>(?i:" + _alternation(names) + r")))"
        r"(?:[ ]*[:=][ ]*|[ ]+)"
        r"(?P<dose>(?>\d+(?:\.\d+)?))"
        r"[ ]*"
        r"(?P<unit>(?>" + _alternation(unit_tokens) + r"))"
        r"[ ]+"
        r"(?P<frequency>(?i:" + _alternation(freq_tokens) + r"))"
        r"[ ]*[.,;]?",
        re.ASCII,
    )


def _recognize_therapy(
    line: str,
    pattern: re.Pattern[str] | None,
    canonical: dict[str, str | None],
) -> TherapyAccepted | Dropped:
    if not line.isascii():
        return Dropped(REASON_NON_ASCII)
    match = pattern.fullmatch(line.strip(_PLAIN_SPACE)) if pattern else None
    if match is None:
        return Dropped(REASON_NO_EXACT_MATCH)
    substance = canonical[match["substance"].lower()]
    if substance is None:
        return Dropped(REASON_AMBIGUOUS_SUBSTANCE)
    return TherapyAccepted(
        substance=substance,
        dose=Decimal(match["dose"]),
        unit=match["unit"],
        frequency=match["frequency"].lower(),
    )


def recognize_therapy_line(
    line: str,
    substances: Collection[str],
    units: Collection[str],
    frequencies: Collection[str],
) -> TherapyAccepted | Dropped:
    """Return the therapy of one line, or why the whole line was dropped."""
    return _recognize_therapy(
        line,
        _build_therapy(substances, units, frequencies),
        _canonical_names(substances),
    )


class TherapyRecognizer:
    """Compiles the three injected sets once; reuse it for many texts."""

    def __init__(
        self,
        substances: Collection[str],
        units: Collection[str],
        frequencies: Collection[str],
    ) -> None:
        self._pattern = _build_therapy(substances, units, frequencies)
        self._canonical = _canonical_names(substances)

    def text(self, text: str) -> TherapyTextResult:
        """Same line and table-row rules as :meth:`Recognizer.text`."""
        accepted, dropped = _scan(
            text, lambda cell: _recognize_therapy(cell, self._pattern, self._canonical)
        )
        return TherapyTextResult(accepted=accepted, dropped=dropped)

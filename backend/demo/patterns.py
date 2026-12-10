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
from collections.abc import Collection
from dataclasses import dataclass, field
from decimal import Decimal

REASON_NON_ASCII = "non-ascii"
REASON_NO_EXACT_MATCH = "no-exact-match"
REASON_AMBIGUOUS_ANALYTE = "ambiguous-analyte"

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


def _recognize_row(
    row: str,
    pattern: re.Pattern[str] | None,
    canonical: dict[str, str | None],
) -> tuple[Accepted, ...] | Dropped:
    """A row is its cells together: one unclean cell drops the whole row."""
    cells = [c for c in _CELL_SEPARATORS.split(row) if c.strip(_PLAIN_SPACE)]
    accepted: list[Accepted] = []
    for cell in cells:
        result = _recognize(cell, pattern, canonical)
        if isinstance(result, Dropped):
            return result
        accepted.append(result)
    return tuple(accepted)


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
        accepted: list[Accepted] = []
        dropped: dict[str, int] = {}
        for row in _LINE_SEPARATORS.split(text):
            result = _recognize_row(row, self._pattern, self._canonical)
            if isinstance(result, Dropped):
                dropped[result.reason] = dropped.get(result.reason, 0) + 1
            else:
                accepted.extend(result)
        return TextResult(accepted=tuple(accepted), dropped=dropped)


def recognize_text(
    text: str, analytes: Collection[str], units: Collection[str]
) -> TextResult:
    """One-shot form of :meth:`Recognizer.text`."""
    return Recognizer(analytes, units).text(text)

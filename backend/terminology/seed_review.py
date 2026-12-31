# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The quotation and the review of a seed row, checked without a database.

Everything here needs only the file (MVP1 design 5). Format: seed/README.md."""

import re
from datetime import date
from typing import Any

from terminology.models import ReviewVerdict, RowOrigin

KEPT = "kept"
DROPPED = "dropped"
TOOL_MAX = 200
_REQUIRED_TEXTS = (
    "quote",
    "text_sha256",
    "origin",
    "review_tool",
    "review_verdict",
    "review_text",
)
_REQUIRED_DAYS = ("quote_checked_on", "reviewed_on")
_OPTIONAL = ("origin_tool", "resolved_by", "resolved_on", "resolution")
REVIEW_FIELDS = frozenset((*_REQUIRED_TEXTS, *_REQUIRED_DAYS, *_OPTIONAL))

_PLAIN_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
# Other ways to write the signs that the patterns below look for. The full-width comma
# is left out: in Chinese it is punctuation, and a number can follow it directly.
_SIGNS = str.maketrans(
    {
        0x2044: "/",  # fraction slash
        0x2215: "/",  # division slash
        0xFF0F: "/",  # full-width slash
        0x215F: "1/",  # fraction numerator one
        0xFF05: "%",  # full-width percent
        0xFF0E: ".",  # full-width full stop
        0xFF0B: "+",  # full-width plus
        0xFF0D: "-",  # full-width minus
        0xFF3E: "^",  # full-width caret
        0x22C5: "·",  # dot operator
        0x2219: "·",  # bullet operator
        0x2236: ":",  # ratio
        0xFF1A: ": ",  # full-width colon: Chinese writes no space after it
    }
)
_VULGAR = "¼-¾⅐-⅞↉"  # "½" and the like, for a character class
# What makes the digits beside it one longer number, a power, a fraction, a ratio, a
# negative number or a percentage. When in doubt the number is not found: a person looks
# again. "1:18" and "1 : 18" are ratios, "table 2: 18" a label; "1: 18" can be both.
_NOT_BEFORE = (
    rf"(?<![\dA-Za-z_.,/÷·^+\-−–{_VULGAR}])(?<![/÷]\s)(?<!\d{{3}}[\s'’])"
    r"(?<!\d:)(?<!\d\s:)(?<!\d\s:\s)(?<!1:\s)"
)
_NOT_BEFORE_GROUP = r"(?<!\d[\s'’])"
_NOT_AFTER = (
    r"(?!\d|\s?[eE]\s?[+\-−]?\s?\d|[.,/÷·\-−–]\d|\s?[/÷:]\s?\d|\s?[%‰^]|[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]"
    rf"|[\s'’]\d{{3}}(?!\d)|\s?[xX×*·]\s?10|\s?[{_VULGAR}]|\s\d+\s?/\s?\d)"
)
_NOT_AFTER_DECIMALS = r"(?![\s'’]\d{1,3}(?!\d))"  # "9.806" of "9.806 65"


def number_in_quotation(number: str, quote: str) -> bool:
    """True if the quotation holds this number, written the same way, as a whole one."""
    if _PLAIN_NUMBER.fullmatch(number) is None:
        return False
    whole, _, decimals = number.partition(".")
    before = _NOT_BEFORE + (_NOT_BEFORE_GROUP if len(whole) == 3 else "")  # "1 018"
    after = _NOT_AFTER + (_NOT_AFTER_DECIMALS if decimals else "")
    pattern = before + re.escape(number) + after
    text = re.sub(r"\s+", " ", quote.translate(_SIGNS))
    return re.search(pattern, text) is not None


def _day(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _missing(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip()


def _form_problem(fields: dict[str, Any]) -> str | None:
    for key in _REQUIRED_TEXTS:
        if _missing(fields[key]):
            return f"fields.{key} must be a non-blank string"
    for key in _REQUIRED_DAYS:
        if _day(fields[key]) is None:
            return f"fields.{key} must be an ISO date"
    for key in _OPTIONAL:
        if fields[key] is not None and _missing(fields[key]):
            return f"fields.{key} must be a non-blank string or null"
    for key in ("origin_tool", "review_tool", "resolved_by"):
        if len(fields[key] or "") > TOOL_MAX:
            return f"fields.{key} is longer than {TOOL_MAX} characters"
    if re.fullmatch(r"[0-9a-f]{64}", fields["text_sha256"]) is None:
        return "fields.text_sha256 must be 64 lowercase hex characters"
    return None


def _resolution_problem(fields: dict[str, Any]) -> str | None:
    given = [
        fields[k] is not None for k in ("resolved_by", "resolved_on", "resolution")
    ]
    if not any(given):
        return None
    if not all(given):
        return "resolved_by, resolved_on and resolution are set together or not at all"
    if fields["review_verdict"] != ReviewVerdict.CONTESTED:
        return "only a contested row can be resolved"
    if _day(fields["resolved_on"]) is None:
        return "fields.resolved_on must be an ISO date"
    if fields["resolution"] not in (KEPT, DROPPED):
        return f"fields.resolution must be {KEPT} or {DROPPED}"
    return None


def review_problem(fields: dict[str, Any]) -> str | None:
    """The same rules as the constraints of ReviewedModel, said for the file."""
    problem = _form_problem(fields)
    if problem:
        return problem
    if fields["origin"] not in RowOrigin.values:
        return "fields.origin must be person or ai"
    if (fields["origin"] == RowOrigin.AI) != (fields["origin_tool"] is not None):
        return "fields.origin_tool is set only and always when origin is ai"
    if fields["review_verdict"] not in ReviewVerdict.values:
        return "fields.review_verdict must be confirmed or contested"
    return _resolution_problem(fields)


def review_values(fields: dict[str, Any]) -> dict[str, Any]:
    """The review columns of a row that `review_problem` accepted."""
    values: dict[str, Any] = {key: fields[key].strip() for key in _REQUIRED_TEXTS}
    values.update({key: _day(fields[key]) for key in _REQUIRED_DAYS})
    values["origin_tool"] = (fields["origin_tool"] or "").strip()
    values["resolved_by"] = (fields["resolved_by"] or "").strip()
    values["resolved_on"] = _day(fields["resolved_on"])
    return values


def usable(fields: dict[str, Any]) -> bool:
    """Confirmed, or contested and kept by a named person."""
    return fields["resolution"] == KEPT or bool(
        fields["review_verdict"] == ReviewVerdict.CONFIRMED
    )

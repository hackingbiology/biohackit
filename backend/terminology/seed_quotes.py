# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""A quotation, an interval and an age limit, checked against the words of a source.

No database and no review here: these checks come before the review (MVP1 design 5). A
function gives its answer, or a `str` that says what is wrong."""

import re
from hashlib import sha256
from typing import Any

from terminology.seed_review import number_in_quotation

INTERVAL_KEYS = frozenset({"number", "to", "unit"})
# The fixed table of Q2852. Twelve months count as one year (`_days`).
DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}
MONTHS_IN_A_YEAR = 12
# Wordings without a digit that mean one unit (Q3797). Any other one is refused.
ONE_UNIT = {
    "weekly": "week",
    "monthly": "month",
    "yearly": "year",
    "annually": "year",
    "every week": "week",
    "every month": "month",
    "every year": "year",
}

type AgeBand = tuple[int | None, int | None]

_COUNT = re.compile(r"[1-9][0-9]{0,4}")
_AGE = re.compile(r"0|[1-9][0-9]{0,2}")
# A letter or digit of a script that writes spaces between words. Chinese does not, so a
# Chinese quotation may begin or end beside another character.
_LETTER = r"[^\W㐀-鿿]"
_UNITS = "|".join(f"{unit}s?" for unit in DAYS)
# Hyphens, dashes, minus signs and tildes: any of them can join a range.
_DASHES = r"\-‐-―−－~～〜∼"
_JOIN = f"[{_DASHES}]"
_MANY = (
    "two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen"
    "|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty"
    "|seventy|eighty|ninety"
)
_NUMBER = rf"(?:\d|\b(?:one|{_MANY}))"
# A unit or a wording that can begin a range: "every month to 7 months".
_OFTEN = (
    rf"(?:{_UNITS}|daily|weekly|fortnight|fortnightly|monthly|quarter|quarterly|yearly"
    r"|annual|annually)"
)
_TO = r"(?:up|to|or|and|through|until|till)"
_ABOUT = (
    r"(?:(?:at (?:the )?(?:least|most)|not? (?:more|less|longer|later) than"
    r"|(?:a )?maximum of|about|around|approximately|even|once) )*"
)
# What stands before the second part of a range: "3 to 6 months", "3- to 6-month",
# "3 months or every 6 months", "3 — 6 months", "monthly to at least every 6 months".
# "X and every Y" is not a range but two intervals.
_IN_A_RANGE = (
    rf"(?:{_NUMBER}(?:[ -]?(?:{_UNITS}))?|{_OFTEN})-?,? ?\(?"
    rf"(?:\b(?:{_TO}[ -])+|{_JOIN} ?){_ABOUT}(?:(?<!and )every {_ABOUT})?$"
)
# A count above one and up to five words after it, without a comma or another break:
# "twice every", "two blood draws every". A unit, an age or a label ("type 2") is no count.
_WORD = (
    rf"(?!\(?(?:{_UNITS}|older|younger)\b)(?!{_JOIN})"
    r"[^\s,;:.!?，；：。、！？]+"
)
_AFTER_A_COUNT = (
    r"(?<!\w)(?<![^\W\d]-)(?<!\btype )(?<!\bstage )(?<!\bage )(?<!\baged )"
    r"(?:(?!0*1(?!\d))\d+(?: ?[x×]|-times)?"
    rf"|(?:twice|thrice|several|multiple|couple|few|dozen|{_MANY})\b)"
    rf"(?:[ -]{_WORD}){{0,5}} ?$"
)
# The last form is that of "1 year 6 months".
_NOT_ALONE = re.compile(
    rf"{_IN_A_RANGE}|{_AFTER_A_COUNT}|{_NUMBER}[ -]?(?:{_UNITS}) $", re.IGNORECASE
)
# "half-yearly", "1 monthly" and "many times yearly" are not one unit either.
_NOT_ONE_UNIT = re.compile(
    rf"{_IN_A_RANGE}|{_AFTER_A_COUNT}|(?:\d|{_JOIN}|\b(?:times|half|semi|bi|tri)) ?$",
    re.IGNORECASE,
)


def _one_line(text: str) -> str:
    """Runs of white space are the only difference that does not count."""
    return " ".join(text.split())


def quotation_sha256(quote: str, text: str) -> str | None:
    """The hash of `text` if it holds the quotation whole, word for word; else None.

    A quotation that cuts a word, a number or a range like "3 – 6" is not whole."""
    wanted = _one_line(quote)
    if not wanted:
        return None
    before = rf"(?<!{_LETTER})" if re.match(_LETTER, wanted[0]) else ""
    after = rf"(?!{_LETTER})" if re.match(_LETTER, wanted[-1]) else ""
    if re.match(rf"{_JOIN}? ?\d", wanted):
        before += rf"(?<![\d.,/:·+{_DASHES}])(?<!\d )(?<!\d{_JOIN} )(?<!\d {_JOIN} )"
    if re.search(rf"\d ?{_JOIN}?$", wanted):
        after += rf"(?![.,/:·'’ ]?\d| ?{_JOIN}? ?\d| ?[%‰])"
    if re.search(before + re.escape(wanted) + after, _one_line(text)) is None:
        return None
    return sha256(text.encode("utf-8")).hexdigest()


def _stands(number: str, before: str, after: str) -> bool:
    """True if the number between the two texts is a whole one. The same digits earlier
    in the text are blanked with zeros, so that they cannot answer in its place."""
    blanked = before.replace(number, "0" * len(number))
    return number_in_quotation(number, blanked + number + after)


def _has_single(number: str, unit: str, text: str) -> bool:
    pattern = rf"{number}([ -]?{re.escape(unit)})(?!{_LETTER})"
    return any(
        _NOT_ALONE.search(text[: found.start()]) is None
        and _stands(number, text[: found.start()], found[1])
        for found in re.finditer(pattern, text)
    )


def _has_pair(number: str, to: str, unit: str, text: str) -> bool:
    joined = rf"{number}(?:-? to | ?[-–] ?){to}"
    pattern = rf"{joined}([ -]?{re.escape(unit)})(?!{_LETTER})"
    return any(
        _NOT_ALONE.search(text[: found.start()]) is None
        and _stands(number, text[: found.start()], " to ")
        and _stands(to, "", found[1])
        for found in re.finditer(pattern, text)
    )


def _has_wording(wording: str, text: str) -> bool:
    pattern = rf"(?<!{_LETTER}){re.escape(wording)}(?!{_LETTER}|-| and a half)"
    return any(
        _NOT_ONE_UNIT.search(text[: found.start()]) is None
        for found in re.finditer(pattern, text)
    )


def _days(number: int, unit: str) -> int:
    if unit == "month":
        years, months = divmod(number, MONTHS_IN_A_YEAR)
        return years * DAYS["year"] + months * DAYS["month"]
    return number * DAYS[unit]


def _wording_days(wording: str, to: Any, quote: str) -> int | str:
    unit = ONE_UNIT.get(wording.casefold())
    if to is not None:
        return "to must be null when number is null"
    if unit is None:
        return f"without a number, unit must be one of {', '.join(ONE_UNIT)}"
    if not _has_wording(wording, _one_line(quote)):
        return f"{wording!r} is not in the quotation as an interval of one {unit}"
    return _days(1, unit)


def interval_days(value: Any, quote: str) -> int | str:
    """The days of an interval written as quoted, an object with number, to and unit.

    `to` is the second number of "3 to 6 months", else null; the shorter one counts
    (Q2852). `number` is null only for a wording of `ONE_UNIT`."""
    if not isinstance(value, dict) or set(value) != INTERVAL_KEYS:
        return "must be null or an object with number, to and unit"
    number, to, unit = value["number"], value["to"], value["unit"]
    if not isinstance(unit, str):
        return "unit must be a string"
    if number is None:
        return _wording_days(unit, to, quote)
    for given in (number, number if to is None else to):
        if not isinstance(given, str) or _COUNT.fullmatch(given) is None:
            return "number and to must be whole numbers above zero, written as strings"
    known = unit.casefold().removesuffix("s")
    if known not in DAYS:
        return f"unit must be one of {', '.join(DAYS)}, or its plural"
    text = _one_line(quote)
    if to is None:
        if not _has_single(number, unit, text):
            return f"'{number} {unit}' is not in the quotation as a whole interval"
    elif int(number) >= int(to):
        return "number must be the shorter of the two and to the longer"
    elif not _has_pair(number, to, unit, text):
        return f"'{number} to {to} {unit}' is not in the quotation"
    return _days(int(number), known)


def _age(
    fields: dict[str, Any], name: str, quote: str, *, one_more_if: bool
) -> int | str | None:
    """A limit in completed years, one more when its `included` flag is `one_more_if`."""
    limit, included = fields[name], fields[f"{name}_included"]
    if limit is None:
        if included is not None:
            return f"fields.{name}_included must be null without fields.{name}"
        return None
    if not isinstance(limit, str) or _AGE.fullmatch(limit) is None:
        return f"fields.{name} must be a whole number of years, written as a string"
    if not isinstance(included, bool):
        return f"fields.{name}_included must be true or false"
    if not number_in_quotation(limit, quote):
        return f"fields.{name}: {limit} is not in the quotation as a whole number"
    return int(limit) + int(included is one_more_if)


def age_band(fields: dict[str, Any], quote: str) -> AgeBand | str:
    """`age_min_years` (included) and `age_max_years` (excluded) from the limits as the
    source words them (MVP1 design 4)."""
    low = _age(fields, "age_from", quote, one_more_if=False)
    if isinstance(low, str):
        return low
    high = _age(fields, "age_to", quote, one_more_if=True)
    if isinstance(high, str):
        return high
    if high is not None and (low or 0) >= high:
        return "fields.age_to: no age is between fields.age_from and fields.age_to"
    return low, high

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Quotations, intervals and age limits against a text. Every text is invented, and no
number in it is that of a real rule."""

from hashlib import sha256
from typing import Any

import pytest

from terminology.seed_quotes import age_band, interval_days, quotation_sha256

TEXT = "INVENTED TEXT. Test Marker B\n  every 18 weeks, and ask again. The end: 7.5 xa."
QUOTE = "Test Marker B every 18 weeks, and ask again."


# --- the quotation ---------------------------------------------------------------------- #


# scenario: terminology-reference-data::a-quotation-that-is-not-in-the-source-is-refused
@pytest.mark.parametrize(
    "quote",
    [
        "Test Marker B every 18 weeks, and ask twice.",  # one word
        "Test Marker B every weeks, and ask again.",
        "test Marker B every 18 weeks",
        "Test Marker B every18 weeks",
        "Test Marker B every 1",  # cuts a number
        "8 weeks, and ask again.",
        "est Marker B every 18 weeks",  # cuts a word
        "Test Marker B every 18 week",
        "The end: 7",
        "5 xa.",
        "",
        " \n ",
    ],
)
def test_a_quotation_that_differs_from_the_text_is_refused(quote: str) -> None:
    assert quotation_sha256(quote, TEXT) is None


@pytest.mark.parametrize(
    "quote", [QUOTE, f"\n {QUOTE.replace(' ', '  ')}\t", "18 weeks"]
)
def test_only_runs_of_white_space_are_equal(quote: str) -> None:
    assert quotation_sha256(quote, TEXT) == sha256(TEXT.encode()).hexdigest()


@pytest.mark.parametrize(
    ("quote", "text"),
    [
        ("6 xa", "3-6 xa"),
        ("000 xa", "1 000 xa"),
        ("up to 3", "up to 3-6 xa"),
        ("up to 3", "up to 3 000 xa"),
        ("up to 3", "up to 3 %"),
        ("6 xa", "3‑6 xa"),  # non-breaking hyphen
        ("6 xa", "3—6 xa"),  # em dash
        ("6 xa", "3~6 xa"),
        ("6 xa", "3～6 xa"),  # full-width tilde
        ("6 xa", "3 – 6 xa"),
        ("6 xa", "3 — 6 xa"),
        ("6 xa", "3- 6 xa"),
        ("– 6 xa", "3 – 6 xa"),
        ("–6 xa", "3–6 xa"),
        ("up to 3", "up to 3‑6 xa"),
        ("up to 3", "up to 3—6 xa"),
        ("up to 3", "up to 3~6 xa"),
        ("up to 3", "up to 3～6 xa"),
        ("up to 3", "up to 3 - 6 xa"),
        ("up to 3", "up to 3 — 6 xa"),
        ("up to 3 –", "up to 3 – 6 xa"),
    ],
)
def test_a_quotation_that_cuts_a_number_is_not_whole(quote: str, text: str) -> None:
    assert quotation_sha256(quote, text) is None


def test_a_quotation_may_end_at_a_full_stop_and_inside_chinese_text() -> None:
    assert quotation_sha256("up to 3", "INVENTED: up to 3. Then more.")
    assert quotation_sha256("18 xa", "INVENTED — 18 xa")
    assert quotation_sha256("up to 3", "INVENTED: up to 3 — then more")
    assert quotation_sha256("虚构文本", "这是虚构文本示例")


# --- intervals -------------------------------------------------------------------------- #


def _interval(number: str | None, unit: str, to: str | None = None) -> dict[str, Any]:
    return {"number": number, "to": to, "unit": unit}


@pytest.mark.parametrize(
    ("value", "quote", "days"),
    [
        (_interval("18", "days"), "every 18 days", 18),
        (_interval("1", "day"), "every 1 day", 1),
        (_interval("3", "weeks"), "every 3\n weeks.", 21),
        (_interval("5", "months"), "every 5 months", 150),
        (_interval("2", "month"), "at 2-month intervals", 60),
        (_interval("11", "months"), "every 11 months", 330),
        (_interval("12", "months"), "every 12 months", 365),
        (_interval("14", "months"), "every 14 months", 425),
        (_interval("24", "months"), "every 24 months", 730),
        (_interval("2", "years"), "every 2 years", 730),
        (_interval("5", "months", "7"), "every 5 to 7 months", 150),
        (_interval("5", "months", "7"), "every 5-7 months", 150),
        (_interval("5", "months", "7"), "every 5 – 7 months", 150),
        (_interval("5", "month", "7"), "at 5- to 7-month intervals", 150),
        (_interval("5", "weeks"), "for 5 months, every 5 weeks", 35),
        (_interval("5", "weeks"), "every 5 weeks to 7 months", 35),
        (_interval("9", "months"), "every 5 weeks at first, then every 9 months", 270),
        (_interval(None, "weekly"), "test it weekly", 7),
        (_interval(None, "monthly"), "test it once monthly", 30),
        (_interval(None, "yearly"), "at 5 months, yearly after that", 365),
        (_interval(None, "Annually"), "Annually, test it", 365),
        (_interval(None, "every week"), "every week", 7),
        (_interval(None, "every month"), "every  month", 30),
        (_interval(None, "every year"), "once every year", 365),
        (_interval(None, "weekly"), "weekly to monthly", 7),
        (_interval(None, "yearly"), "1 test yearly", 365),
        (_interval(None, "yearly"), "after 2 tests, yearly", 365),
        (_interval(None, "monthly"), "at 5 weeks repeat tests monthly", 30),
        (_interval("7", "months"), "every 5 weeks at first and every 7 months", 210),
        (_interval("7", "months"), "every month and every 7 months", 210),
        (_interval("5", "months"), "after 2 tests, every 5 months", 150),
        (_interval("5", "months"), "1 test every 5 months", 150),
        (_interval("5", "months"), "test Marker B12 every 5 months", 150),
        (_interval("5", "months"), "with type 2 xa every 5 months", 150),
        (_interval("5", "months"), "from 41 years on every 5 months", 150),
        (_interval("5", "months"), "41 and older every 5 months", 150),
        (_interval(None, "yearly"), "after the 2nd test yearly", 365),
    ],
)
def test_an_interval_becomes_days(value: Any, quote: str, days: int) -> None:
    assert interval_days(value, quote) == days


# scenario: measurement-planning::an-interval-that-is-not-in-the-quotation-is-refused
@pytest.mark.parametrize(
    ("value", "quote"),
    [
        (_interval("5", "months"), "test it regularly"),
        (_interval("5", "months"), "every 6 months"),
        (_interval("5", "months"), "every 15 months"),  # part of a longer number
        (_interval("5", "months"), "every 1.5 months"),
        (_interval("5", "months"), "every 1/5 months"),
        (_interval("500", "days"), "every 1 500 days"),
        (_interval("5", "months"), "every 5 weeks"),  # another unit
        (_interval("5", "months"), "5 times in 6 months"),  # not together
        (_interval("5", "months"), "5 tests, then 15 months"),
        (_interval("5", "month"), "every 5 months"),  # not as quoted
        (_interval("5", "months"), "every 5 monthsly"),
        (_interval("5", "months"), "every five months"),
        # the shorter one is hidden
        (_interval("7", "months"), "every 5 to 7 months"),
        (_interval("7", "months"), "every 5-7 months"),
        (_interval("7", "months"), "every 5 – 7 months"),
        (_interval("7", "months"), "every 5 or 7 months"),
        (_interval("7", "months"), "every 5 weeks to 7 months"),
        (_interval("7", "months"), "after 1 year 7 months"),
        (_interval("7", "month"), "at 5- to 7-month intervals"),
        (_interval("7", "month"), "at 5-to-7-month intervals"),
        (_interval("7", "months"), "every 5—7 months"),  # em dash
        (_interval("7", "months"), "every 5 — 7 months"),
        (_interval("7", "months"), "every 5‑7 months"),  # non-breaking hyphen
        (_interval("7", "months"), "every 5 − 7 months"),  # minus sign
        (_interval("7", "months"), "every 5~7 months"),
        (_interval("7", "months"), "every 5 ～ 7 months"),  # full-width tilde
        (_interval("7", "months"), "every 5 up to 7 months"),
        (_interval("7", "months"), "every 5 months and up to 7 months"),
        (_interval("7", "months"), "every 5 months or every 7 months"),
        (_interval("7", "months"), "every five weeks to 7 months"),
        (_interval("7", "months"), "every five to 7 months"),
        (_interval("7", "months"), "every eighteen weeks or 7 months"),
        (_interval("7", "months"), "after one year 7 months"),
        (_interval("5", "months"), "every 5 to 7 months"),  # without its second number
        (_interval("5", "months", "7"), "every 5 months, then 7 months"),
        (_interval("5", "months", "7"), "every 15 to 7 months"),
        (_interval("5", "months", "7"), "every 5 to 7.5 months"),
        (_interval("5", "months", "7"), "every 3 to 5 to 7 months"),
        (_interval("7", "months"), "monthly to every 7 months"),
        (_interval("7", "months"), "weekly or every 7 months"),
        (_interval("7", "months"), "biweekly or once every 7 months"),
        (_interval("7", "months"), "every month to 7 months"),
        (_interval("7", "months"), "every month — 7 months"),
        (_interval("7", "months"), "every month (or 7 months)"),
        (_interval("7", "months"), "every 5 months to at least 7 months"),
        (_interval("7", "months"), "every 5 months up to every 7 months"),
        (_interval("7", "months", "9"), "every month to 7 to 9 months"),
        # several tests in one interval
        (_interval("5", "months"), "twice every 5 months"),
        (_interval("5", "months"), "3 times every 5 months"),
        (_interval("5", "months"), "3x every 5 months"),
        (_interval("5", "months"), "two tests every 5 months"),
        (_interval("5", "months"), "2 blood draws in 5 months"),
        (_interval("5", "months"), "several tests per 5 months"),
        (_interval("5", "months"), "on average 2 tests every 5 months"),
        (_interval("5", "months", "7"), "2 times every 5 to 7 months"),
        (_interval(None, "every year"), "two blood draws every year"),
        (_interval(None, "yearly"), "2 assessments yearly"),
        (_interval(None, "every year"), "twice in every year"),
        (_interval(None, "yearly"), "1-2 tests yearly"),
        (_interval(None, "yearly"), "every year"),
        (_interval(None, "yearly"), "twice yearly"),
        (_interval(None, "yearly"), "half-yearly"),
        (_interval(None, "monthly"), "3 monthly"),
        (_interval(None, "monthly"), "three monthly"),
        (_interval(None, "monthly"), "weekly to monthly"),
        (_interval(None, "yearly"), "every 5 months to yearly"),
        (_interval(None, "yearly"), "every 5 months or yearly"),
        (_interval(None, "yearly"), "every 5 months, or at least yearly"),
        (_interval(None, "yearly"), "every 5 months — yearly"),
        (_interval(None, "yearly"), "quarterly to yearly"),
        (_interval(None, "every year"), "every month up to every year"),
        (_interval(None, "yearly"), "2x yearly"),
        (_interval(None, "yearly"), "2 × yearly"),
        (_interval(None, "every year"), "two tests every year"),
        (_interval(None, "every year"), "2 blood tests every year"),
        (_interval(None, "annually"), "3 measurements annually"),
        (_interval(None, "annually"), "semiannually"),
        (_interval(None, "every year"), "3 times every year"),
        (_interval(None, "every year"), "every year and a half"),
        (_interval(None, "every week"), "every weekday"),
    ],
)
def test_an_interval_that_the_quotation_does_not_state_is_refused(
    value: Any, quote: str
) -> None:
    problem = interval_days(value, quote)
    assert isinstance(problem, str)
    assert "is not in the quotation" in problem


@pytest.mark.parametrize(
    ("value", "said"),
    [
        (5, "an object"),
        ("5 months", "an object"),
        ({"number": "5", "unit": "months"}, "an object"),
        ({**_interval("5", "months"), "days": 150}, "an object"),
        ({"number": "5", "to": None, "unit": None}, "unit must be a string"),
        ({"number": 5, "to": None, "unit": "months"}, "whole numbers"),
        ({"number": "5", "to": 7, "unit": "months"}, "whole numbers"),
        (_interval("0", "months"), "whole numbers"),
        (_interval("1.5", "months"), "whole numbers"),
        (_interval("9" * 5000, "months"), "whole numbers"),
        (_interval("5", "hours"), "unit must be one of"),
        (_interval("5", "s"), "unit must be one of"),
        (_interval("7", "months", "5"), "the shorter"),
        (_interval("5", "months", "5"), "the shorter"),
        (_interval(None, "quarterly"), "without a number"),
        (_interval(None, "regularly"), "without a number"),
        (_interval(None, "yearly", "5"), "to must be null"),
    ],
)
def test_another_form_of_interval_is_refused(value: Any, said: str) -> None:
    quote = "5 months, 1.5 months, 5 hours, 7 to 5 months, quarterly, regularly, yearly"
    problem = interval_days(value, quote)
    assert isinstance(problem, str)
    assert said in problem


# --- age limits ------------------------------------------------------------------------- #


def _ages(
    low: Any = None, low_in: Any = None, high: Any = None, high_in: Any = None
) -> dict[str, Any]:
    return {
        "age_from": low,
        "age_from_included": low_in,
        "age_to": high,
        "age_to_included": high_in,
    }


@pytest.mark.parametrize(
    ("fields", "band"),
    [
        (_ages(), (None, None)),
        (_ages("41", True), (41, None)),
        (_ages("41", False), (42, None)),
        (_ages(None, None, "52", True), (None, 53)),
        (_ages(None, None, "52", False), (None, 52)),
        (_ages("41", True, "52", True), (41, 53)),
        (_ages("41", True, "41", True), (41, 42)),
    ],
)
def test_the_age_band_follows_from_the_quoted_limits(
    fields: dict[str, Any], band: tuple[int | None, int | None]
) -> None:
    assert age_band(fields, "from 41 to 52 years") == band


@pytest.mark.parametrize(
    ("fields", "named"),
    [
        (_ages("42", True), "fields.age_from:"),
        (_ages("4", True), "fields.age_from:"),
        (_ages(None, None, "53", False), "fields.age_to:"),
        (_ages("41"), "fields.age_from_included"),
        (_ages("41", "yes"), "fields.age_from_included"),
        (_ages(None, True), "fields.age_from_included"),
        (_ages(None, None, None, False), "fields.age_to_included"),
        (_ages(41, True), "fields.age_from must"),
        (_ages("41.5", True), "fields.age_from must"),
        (_ages("52", True, "41", True), "no age"),
        (_ages("41", False, "41", True), "no age"),
        (_ages(None, None, "0", False), "no age"),
    ],
)
def test_an_age_limit_that_cannot_be_used_is_refused(
    fields: dict[str, Any], named: str
) -> None:
    problem = age_band(fields, "from 41 to 52 years, 0, 41.5")
    assert isinstance(problem, str)
    assert named in problem

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests for the strict whole-line therapy recognizer (no database needed).

The substance, unit and frequency sets are test fixtures only; the module holds
none of them.
"""

from decimal import Decimal

import pytest

from demo.patterns import (
    REASON_AMBIGUOUS_SUBSTANCE,
    REASON_NO_EXACT_MATCH,
    REASON_NON_ASCII,
    Dropped,
    TherapyAccepted,
    TherapyRecognizer,
    recognize_therapy_line,
)

SUBSTANCES = {"rapamycin", "Sirolimus", "metformin", "Metformin"}
UNITS = {"mg", "ug", "g"}
FREQUENCIES = {"daily", "weekly", "twice daily", "every other day"}

ACCEPTED = [
    ("rapamycin 5 mg weekly", "rapamycin", "5", "mg", "weekly"),
    ("Rapamycin: 5 mg weekly", "rapamycin", "5", "mg", "weekly"),
    ("RAPAMYCIN = 2.5 mg Daily", "rapamycin", "2.5", "mg", "daily"),
    ("rapamycin:5mg weekly", "rapamycin", "5", "mg", "weekly"),
    ("  sirolimus 500 ug twice daily  ", "Sirolimus", "500", "ug", "twice daily"),
    ("rapamycin 6 mg every other day.", "rapamycin", "6", "mg", "every other day"),
    ("rapamycin 6 mg daily;", "rapamycin", "6", "mg", "daily"),
]


# scenario: product-walkthrough::therapy-line-accepted
@pytest.mark.parametrize(("line", "substance", "dose", "unit", "frequency"), ACCEPTED)
def test_exact_therapy_line_is_accepted(line, substance, dose, unit, frequency):
    assert recognize_therapy_line(line, SUBSTANCES, UNITS, FREQUENCIES) == (
        TherapyAccepted(substance, Decimal(dose), unit, frequency)
    )


REJECTED = [
    "~5 mg daily",
    "rapamycin ~5 mg daily",
    "rapamycin 5-6 mg weekly",
    "rapamycin 5 to 6 mg weekly",
    "rapamycin 5 mg weekly?",
    "rapamycin 5 mg weekly maybe",
    "about 5 mg",
    "about rapamycin 5 mg weekly",
    "rapamycin about 5 mg weekly",
    "rapamycin < 5 mg weekly",
    "rapamycin 5 mg",
    "rapamycin 5 weekly",
    "rapamycin 5 IU weekly",
    "rapamycin 5 mg fortnightly",
    "rapamycin 5 mg sometimes",
    "rapamycin 5 mg weekly and sirolimus 500 ug daily",
    "rapamycin 5 mg 6 mg weekly",
    "rapamycin -5 mg weekly",
    "rapamycin 5,000 mg weekly",
    "rapamycin 5e3 mg weekly",
    "rapamycin 5 mg weekly 2 mg daily",
    "unknownol 5 mg weekly",
    "",
]

NON_ASCII = [
    "rapamycin 5 mg weekly",
    "rapamycin ５ mg weekly",
    "rapamycin ≈ 5 mg weekly",
    "rapamycin 5 mg weekly ✓",
    "rapamycin 5 µg weekly",
]


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
@pytest.mark.parametrize("line", REJECTED)
def test_any_other_content_gives_no_record_and_a_reason(line):
    result = recognize_therapy_line(line, SUBSTANCES, UNITS, FREQUENCIES)
    assert result == Dropped(REASON_NO_EXACT_MATCH)


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
@pytest.mark.parametrize("line", NON_ASCII)
def test_non_ascii_line_is_dropped(line):
    result = recognize_therapy_line(line, SUBSTANCES, UNITS, FREQUENCIES)
    assert result == Dropped(REASON_NON_ASCII)


# scenario: product-walkthrough::ambiguous-or-unknown-substance-dropped
def test_names_differing_only_by_case_are_ambiguous():
    result = recognize_therapy_line(
        "metformin 500 mg daily", SUBSTANCES, UNITS, FREQUENCIES
    )
    assert result == Dropped(REASON_AMBIGUOUS_SUBSTANCE)


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
@pytest.mark.parametrize("empty", ["substances", "units", "frequencies"])
def test_an_empty_injected_set_accepts_nothing(empty):
    sets = {"substances": SUBSTANCES, "units": UNITS, "frequencies": FREQUENCIES}
    sets[empty] = set()
    result = recognize_therapy_line("rapamycin 5 mg weekly", **sets)
    assert result == Dropped(REASON_NO_EXACT_MATCH)


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
def test_table_row_with_an_unclean_cell_is_dropped_whole():
    recognizer = TherapyRecognizer(SUBSTANCES, UNITS, FREQUENCIES)
    text = "rapamycin 5 mg weekly|approx.\nrapamycin 5 mg weekly|sirolimus 1 mg daily"
    result = recognizer.text(text)
    assert [(a.substance, a.frequency) for a in result.accepted] == [
        ("rapamycin", "weekly"),
        ("Sirolimus", "daily"),
    ]
    assert result.dropped == {REASON_NO_EXACT_MATCH: 1}

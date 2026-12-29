# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Tests for the strict whole-line lab recognizer (no database needed).

The analyte and unit sets below are test fixtures only; the module itself
holds none.
"""

from decimal import Decimal

import pytest

from demo.patterns import (
    REASON_AMBIGUOUS_ANALYTE,
    REASON_NO_EXACT_MATCH,
    REASON_NON_ASCII,
    Accepted,
    Dropped,
    recognize_line,
    recognize_text,
)

ANALYTES = {"ferritin", "LDL", "LDL cholesterol", "vitamin B12"}
UNITS = {"ng/mL", "mg/dL", "pg/mL"}

ACCEPTED = [
    ("ferritin 85 ng/mL", "ferritin", "85", "ng/mL"),
    ("Ferritin: 85 ng/mL", "ferritin", "85", "ng/mL"),
    ("FERRITIN = 85.5 ng/mL", "ferritin", "85.5", "ng/mL"),
    ("ferritin:85ng/mL", "ferritin", "85", "ng/mL"),
    ("  ferritin 85 ng/mL  ", "ferritin", "85", "ng/mL"),
    ("ferritin 85 ng/mL.", "ferritin", "85", "ng/mL"),
    ("ferritin 85 ng/mL,", "ferritin", "85", "ng/mL"),
    ("ferritin 85 ng/mL;", "ferritin", "85", "ng/mL"),
    ("ldl cholesterol: 100 mg/dL", "LDL cholesterol", "100", "mg/dL"),
    ("LDL 100 mg/dL", "LDL", "100", "mg/dL"),
    ("vitamin b12 : 450 pg/mL", "vitamin B12", "450", "pg/mL"),
    ("ferritin 0.5 ng/mL", "ferritin", "0.5", "ng/mL"),
    ("ferritin 007 ng/mL", "ferritin", "007", "ng/mL"),
]

REJECTED = [
    "ferritin <5 ng/mL",
    "ferritin < 5 ng/mL",
    "ferritin >300 ng/mL",
    "ferritin > 300 ng/mL",
    "ferritin ~5 ng/mL",
    "ferritin ~ 5 ng/mL",
    "ferritin ≤ 5 ng/mL",
    "ferritin ≥ 5 ng/mL",
    "ferritin ≈ 5 ng/mL",
    "ferritin ≦ 5 ng/mL",
    "ferritin ≧ 5 ng/mL",
    "ferritin ～5 ng/mL",
    "ferritin ∼5 ng/mL",
    "ferritin ≃5 ng/mL",
    "ferritin 〜5 ng/mL",
    "ferritin ﹤5 ng/mL",
    "ferritin ﹥5 ng/mL",
    "approx. ferritin 85 ng/mL",
    "about ferritin 85 ng/mL",
    "roughly ferritin 85 ng/mL",
    "circa ferritin 85 ng/mL",
    "around ferritin 85 ng/mL",
    "ferritin approx. 85 ng/mL",
    "ferritin about 85 ng/mL",
    "ferritin 85 ng/mL approx.",
    "ferritin 85 ng/mL about",
    "ferritin 85 ng/mL roughly",
    "ferritin 85 ng/mL circa",
    "ferritin 85 ng/mL around",
    "Roughly, LDL 100 mg/dL",
    "LDL 100 mg/dL, roughly",
    "ferritin 5-10 ng/mL",
    "ferritin 5 - 10 ng/mL",
    "ferritin 5 to 10 ng/mL",
    "ferritin ±5 ng/mL",
    "ferritin 85 ± 5 ng/mL",
    "ferritin -5 ng/mL",
    "ferritin +5 ng/mL",
    "ferritin 85 90 ng/mL",
    "ferritin 85 ng/mL 90 ng/mL",
    "ferritin 85 and LDL 100 mg/dL",
    "ferritin 85",
    "ferritin ng/mL",
    "ferritin 85 mcg/L",
    "ferritin 85 NG/ML",
    "ferritin 85 ng/mL high",
    "ferritin 85 ng/mL (normal)",
    "ferritin 85 ng/mL!",
    "ferritin 85 ng/mL..",
    "my ferritin 85 ng/mL",
    "ferritin was 85 ng/mL",
    "ferritin is 85 ng/mL",
    "ferritin: about 85 ng/mL",
    "ferritin 8 5 ng/mL",
    "ferritin 1,000 ng/mL",
    "ferritin 85,5 ng/mL",
    "ferritin 85.5.5 ng/mL",
    "ferritin 85. ng/mL",
    "ferritin .5 ng/mL",
    "ferritin 1e3 ng/mL",
    "ferritin 85 ng/mL",
    "ferritin 85 ng/mL",
    "ferritin １２ ng/mL",
    "ferritin ８５ ng/mL",
    "ferritin 85 ng/mL​",
    "ferritin 85 ng/mL✓",
    "ferritin: : 85 ng/mL",
    "ferritin::85 ng/mL",
    "ferritin 85 ng/mL ?",
    "ferritin(85) ng/mL",
    "ferritin 85 ng/mL #",
    "ferritinx 85 ng/mL",
    "ferritin85 ng/mL",
    "cholesterol 100 mg/dL",
    "LDL cholesterol high 100 mg/dL",
    "ferritin 85 ng/",
    "",
    "   ",
    "ferritin",
    "85 ng/mL",
]


# scenario: product-walkthrough::exact-line-accepted
@pytest.mark.parametrize(("line", "analyte", "value", "unit"), ACCEPTED)
def test_exact_line_is_accepted(line, analyte, value, unit):
    assert recognize_line(line, ANALYTES, UNITS) == Accepted(
        analyte, Decimal(value), unit
    )


# scenario: product-walkthrough::exact-line-accepted
def test_longest_analyte_name_wins_and_text_keeps_order():
    text = "LDL cholesterol: 100 mg/dL\nferritin 85 ng/mL\n| LDL = 90 mg/dL |"
    result = recognize_text(text, ANALYTES, UNITS)
    assert [(a.analyte, a.value) for a in result.accepted] == [
        ("LDL cholesterol", Decimal("100")),
        ("ferritin", Decimal("85")),
        ("LDL", Decimal("90")),
    ]
    assert result.dropped == {}


# scenario: product-walkthrough::exact-line-accepted
def test_table_cells_are_separate_lines():
    result = recognize_text("ferritin 85 ng/mL\tLDL 100 mg/dL", ANALYTES, UNITS)
    assert len(result.accepted) == 2


# scenario: product-walkthrough::any-other-content-dropped
@pytest.mark.parametrize("line", [r for r in REJECTED if r.isascii()])
def test_any_other_ascii_content_is_dropped(line):
    assert recognize_line(line, ANALYTES, UNITS) == Dropped(REASON_NO_EXACT_MATCH)


# scenario: product-walkthrough::non-ascii-line-dropped
@pytest.mark.parametrize("line", [r for r in REJECTED if not r.isascii()])
def test_non_ascii_line_is_dropped(line):
    assert recognize_line(line, ANALYTES, UNITS) == Dropped(REASON_NON_ASCII)


# scenario: product-walkthrough::any-other-content-dropped
def test_rejected_table_is_large_enough():
    assert len(REJECTED) >= 40


# scenario: product-walkthrough::any-other-content-dropped
def test_no_analytes_or_units_means_everything_is_dropped():
    assert recognize_line("ferritin 85 ng/mL", set(), UNITS) == Dropped(
        REASON_NO_EXACT_MATCH
    )
    assert recognize_line("ferritin 85 ng/mL", ANALYTES, set()) == Dropped(
        REASON_NO_EXACT_MATCH
    )


# scenario: product-walkthrough::any-other-content-dropped
def test_text_counts_drops_per_reason_and_ignores_blank_lines():
    text = "\n".join(
        [
            "ferritin 85 ng/mL",
            "",
            "ferritin <5 ng/mL",
            "approx. ferritin 85 ng/mL",
            "ferritin 85 ng/mL",
            "ferritin ≈ 5 ng/mL",
        ]
    )
    result = recognize_text(text, ANALYTES, UNITS)
    assert len(result.accepted) == 2
    assert result.dropped == {REASON_NO_EXACT_MATCH: 2, REASON_NON_ASCII: 1}
    assert recognize_text(text, ANALYTES, UNITS) == result


# scenario: product-walkthrough::any-other-content-dropped
def test_shorter_analyte_name_is_not_a_fallback_for_a_longer_one():
    analytes = {"Ca", "CA 125"}
    assert recognize_line("CA 125 U/mL", analytes, {"U/mL"}) == Dropped(
        REASON_NO_EXACT_MATCH
    )
    assert recognize_line("CA 125 5 U/mL", analytes, {"U/mL"}) == Accepted(
        "CA 125", Decimal("5"), "U/mL"
    )


# scenario: product-walkthrough::any-other-content-dropped
def test_analytes_differing_only_by_case_are_ambiguous_and_dropped():
    analytes = {"Ca", "CA"}
    for line in ("Ca 9.5 mg/dL", "CA 9.5 mg/dL", "ca 9.5 mg/dL"):
        assert recognize_line(line, analytes, UNITS) == Dropped(
            REASON_AMBIGUOUS_ANALYTE
        )
    result = recognize_text("Ca 9.5 mg/dL", analytes, UNITS)
    assert result.dropped == {REASON_AMBIGUOUS_ANALYTE: 1}


# scenario: product-walkthrough::non-ascii-line-dropped
def test_unicode_line_separator_does_not_hide_a_second_line():
    text = "ferritin 85 ng/mL ferritin 90 ng/mL"
    result = recognize_text(text, ANALYTES, UNITS)
    assert result.accepted == ()
    assert result.dropped == {REASON_NON_ASCII: 1}


# scenario: product-walkthrough::table-line-with-a-qualifier-cell-dropped
@pytest.mark.parametrize(
    ("row", "reason"),
    [
        ("ferritin 85 ng/mL | approx.", REASON_NO_EXACT_MATCH),
        ("Roughly\tLDL 100 mg/dL", REASON_NO_EXACT_MATCH),
        ("| ferritin 5 ng/mL | < |", REASON_NO_EXACT_MATCH),
        ("ferritin 85 ng/mL | LDL 100 mg/dL | ≈", REASON_NON_ASCII),
    ],
)
def test_table_row_with_one_unclean_cell_is_dropped_whole(row, reason):
    result = recognize_text(row, ANALYTES, UNITS)
    assert result.accepted == ()
    assert result.dropped == {reason: 1}


# scenario: product-walkthrough::table-line-with-a-qualifier-cell-dropped
def test_table_row_with_only_clean_cells_is_kept():
    result = recognize_text("| ferritin 5 ng/mL |\tLDL 100 mg/dL |", ANALYTES, UNITS)
    assert [a.analyte for a in result.accepted] == ["ferritin", "LDL"]
    assert result.dropped == {}

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The strict parser of `biohackit-draft/1` (MVP1 c1 part 1). Invented values only."""

import json
from typing import Any

import pytest

from drafts.parsing import (
    MAX_BLOCK_BYTES,
    MAX_ITEMS,
    MAX_LINES,
    MAX_LONG_TEXT,
    MAX_TEXT,
    DraftError,
    parse,
)

RESULT = {"name": "Marker B", "value": "1.50", "origin": "read"}


def block(**sections: Any) -> str:
    return json.dumps({"format": "biohackit-draft/1", **sections})


def results(*rows: Any) -> str:
    return block(lab_reports=[{"results": list(rows)}])


def refused(text: Any) -> tuple[str, str]:
    with pytest.raises(DraftError) as caught:
        parse(text)
    return caught.value.code, caught.value.path


FIRST = "lab_reports[0].results[0]"


@pytest.mark.parametrize(
    ("text", "code", "path"),
    [
        (None, "not_text", "block"),
        ("a\x00", "bad_text", "block"),
        ("a\ud800", "bad_text", "block"),
        ("not json", "not_json", "block"),
        ('```json\n{"format": "biohackit-draft/1"}\n```', "not_json", "block"),
        ("[" * 60_000, "not_json", "block"),
        ('{"format": NaN}', "not_json", "block"),
        ("[]", "unknown_format", "format"),
        ("{}", "unknown_format", "format"),
        ('{"format": "biohackit-draft/2"}', "unknown_format", "format"),
        ('{"format": "x", "format": "y"}', "repeated_key", "format"),
        (block(), "empty", ""),
        (block(profile={"sex": None}, intakes=[]), "empty", ""),
        (block(plan=[]), "unknown_key", "plan"),
        (block(profile={"name": "x"}), "unknown_key", "profile.name"),
        (block(profile=[]), "not_an_object", "profile"),
        (block(profile={"height": 111}), "not_text", "profile.height"),
        (block(profile={"birth_year": True}), "not_text", "profile.birth_year"),
        (block(profile={"birth_year": 1.5}), "not_text", "profile.birth_year"),
        (block(intakes={}), "not_a_list", "intakes"),
        (block(intakes=["x"]), "not_an_object", "intakes[0]"),
        (block(intakes=[{}]), "not_in_list", "intakes[0].action"),
        (block(intakes=[{"action": "ADD"}]), "not_in_list", "intakes[0].action"),
        (block(intakes=[{"action": ["add"]}]), "not_in_list", "intakes[0].action"),
        (
            block(intakes=[{"action": "add", "taken": {}}]),
            "not_in_list",
            "intakes[0].taken.origin",
        ),
        (
            block(intakes=[{"action": "add", "amount": "1"}]),
            "unknown_key",
            "intakes[0].amount",
        ),
        (
            block(
                intakes=[
                    {
                        "action": "add",
                        "taken": {"origin": "told", "still_taking": "yes"},
                    }
                ]
            ),
            "not_yes_no",
            "intakes[0].taken.still_taking",
        ),
        (results({"name": "Marker B"}), "not_in_list", f"{FIRST}.origin"),
        (results({**RESULT, "origin": "guessed"}), "not_in_list", f"{FIRST}.origin"),
        (results({**RESULT, "value": 1.5}), "not_text", f"{FIRST}.value"),
        (results({**RESULT, "value": "\x00"}), "bad_text", f"{FIRST}.value"),
        (results({**RESULT, "value": "\ud800"}), "bad_text", f"{FIRST}.value"),
        (results({**RESULT, "status": "high"}), "unknown_key", f"{FIRST}.status"),
        (results({**RESULT, "name": "x" * 201}), "too_long", f"{FIRST}.name"),
        (block(profile={"sex": "x"}, missing=[1]), "not_text", "missing[0]"),
    ],
)
def test_what_is_not_the_format_is_refused_with_its_place(text, code, path):
    assert refused(text) == (code, path)


@pytest.mark.parametrize(
    "value",
    ["2026", "01/02/2026", "2026-13", "2026-02-30", "0000-01", "2026-1-2", "٢٠٢٦-01"],
)
def test_a_wrong_date_is_refused(value):
    text = block(lab_reports=[{"sample_date": value}])
    assert refused(text) == ("bad_date", "lab_reports[0].sample_date")


@pytest.mark.parametrize("value", ["2026-02", "2026-02-28", "", None])
def test_a_date_is_kept_as_sent(value):
    parsed = parse(block(lab_reports=[{"sample_date": value}]))
    assert parsed.lines[0].values["sample_date"] == (value or "")


def test_fifty_results_in_a_report_and_not_one_more():
    assert len(parse(results(*[RESULT] * 50)).lines) == 51
    assert refused(results(*[RESULT] * 51)) == ("too_many", "lab_reports[0].results")


def test_the_other_limits():
    product = {"action": "add"}
    assert len(parse(block(intakes=[product] * MAX_ITEMS)).lines) == MAX_ITEMS
    too_many = block(intakes=[product] * (MAX_ITEMS + 1))
    assert refused(too_many) == ("too_many", "intakes")
    fits = parse(results({**RESULT, "name": "x" * MAX_TEXT}))
    assert fits.lines[1].values["name"] == "x" * MAX_TEXT
    note = {"action": "add", "note": "x" * MAX_LONG_TEXT}
    assert parse(block(intakes=[note])).lines[0].values["note"] == note["note"]
    long_note = {"action": "add", "note": "x" * (MAX_LONG_TEXT + 1)}
    assert refused(block(intakes=[long_note])) == ("too_long", "intakes[0].note")
    # the size is in bytes: spaces around the block count, and so do long characters
    text = results(RESULT)
    assert parse(text + " " * (MAX_BLOCK_BYTES - len(text))).lines
    assert refused(text + " " * (MAX_BLOCK_BYTES - len(text) + 1)) == (
        "too_long",
        "block",
    )
    assert refused("é" * (MAX_BLOCK_BYTES // 2 + 1)) == ("too_long", "block")


def test_the_lines_of_a_whole_block_are_limited():
    """Each list is within its own limit; only the total is over."""
    full = {"action": "add", "ingredients": [{"origin": "read"}] * (MAX_ITEMS - 1)}
    products = [full] * (MAX_LINES // MAX_ITEMS)
    assert len(parse(block(intakes=products)).lines) == MAX_LINES
    over = block(intakes=[*products, {"action": "stop"}])
    assert refused(over) == ("too_many_lines", "")


def test_text_is_kept_as_sent_and_a_year_may_be_a_number():
    line = parse(results({**RESULT, "value": " < 1,50 "})).lines[1]
    assert line.values["value"] == " < 1,50 "
    assert (line.values["unit"], line.parent) == ("", 0)
    profile = parse(block(profile={"birth_year": 1900})).lines[0]
    assert profile.values["birth_year"] == "1900"


def test_children_point_to_their_own_parent():
    ingredient = {"name": "Substance A", "origin": "read"}
    product = {"action": "add", "ingredients": [ingredient, ingredient]}
    parsed = parse(block(profile={"sex": "x"}, intakes=[product, product]))
    assert [line.parent for line in parsed.lines] == [None, None, 1, 1, None, 4, 4]


def test_a_key_of_the_sender_is_named_short_and_plain():
    code, path = refused(block(**{"é" + "k" * 500: 1}))
    assert code == "unknown_key"
    assert path == "\\xe9" + "k" * 59

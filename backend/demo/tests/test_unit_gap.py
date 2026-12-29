# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`demo_unit_gap` tests: hand-written snapshots, SYNTHETIC terminology, no units."""

import hashlib
import io
import json
from datetime import date
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command

from demo.extract import Terminology
from demo.patterns import Accepted, Dropped, recognize_line
from demo.unit_gap import Candidate, candidate, token_shape
from terminology.models import LoincTerm, Source, Unit

FORUM = "forum.example"
BLOG = "blog.example"
LINK = f"https://{FORUM}/u/alice"


@pytest.fixture
def names(db):
    """LOINC names only: the Unit table stays empty, as on a migrated database."""
    source = Source.objects.create(
        name="SYNTHETIC",
        version="1",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 12, 11),
    )
    rows = [
        ("99999-1", "Synthetic ferritin", "", "MCnc"),
        ("99999-2", "Synthetic ldl", "", "MCnc"),
        ("99999-3", "Twin", "Twin A", "MCnc"),
        ("99999-4", "Twin", "Twin B", "MCnc"),
    ]
    for num, component, short_name, prop in rows:
        LoincTerm.objects.create(
            loinc_num=num,
            component=component,
            short_name=short_name,
            property=prop,
            status="ACTIVE",
            source=source,
        )


def post(number: int, user: str, cooked: str) -> dict[str, object]:
    return {
        "post_number": number,
        "username": user,
        "created_at": "2026-03-01T10:00:00Z",
        "cooked": cooked,
    }


def write_snapshot(root: Path, source: str, url: str, body: str) -> None:
    source_dir = root / source
    source_dir.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(body.encode()).hexdigest()
    name = f"{sha[:16]}.json"
    snapshot = {"url": url, "sha256": sha, "body": body}
    (source_dir / name).write_text(json.dumps(snapshot), encoding="utf-8")
    entry = {
        "url": url,
        "fetched_at": "2026-12-09T10:00:00Z",
        "sha256": sha,
        "file": name,
    }
    with (source_dir / "index.jsonl").open("a", encoding="utf-8") as index:
        index.write(json.dumps(entry) + "\n")


POSTS = [
    post(1, "alice", "<p>synthetic ferritin 85 ng/mL</p><p>synthetic ferritin 85</p>"),
    post(2, "alice", "<p>Synthetic Ferritin: 90 ng/mL.</p>"),
    post(3, "bob", "<p>twin 5 ng/mL</p><p>synthetic ldl 7 (note)</p>"),
    post(4, "carol", "<table><tr><td>synthetic ferritin 9 ng/mL</td><td>approx.</td></tr></table>"),
    post(5, "dave", "<table><tr><td>synthetic ferritin 9 ng/mL</td><td>synthetic ldl 100 mg/dL</td></tr></table>"),
    post(6, "erin", "<p>synthetic ferritin about 85 ng/mL</p><p>mystery 3 ng/mL</p>"),
    # The unit slot holding a value, a name and a link: counted, never printed.
    post(7, "frank", "<p>synthetic ferritin 85 /84/83</p><p>synthetic ferritin 85 @alice</p>"),
    post(8, "frank", "<p>synthetic ferritin 85 " + LINK + "</p>"),
]  # fmt: skip


def corpus(root: Path) -> Path:
    write_snapshot(
        root,
        FORUM,
        f"https://{FORUM}/t/42.json",
        json.dumps({"post_stream": {"posts": POSTS}}),
    )
    write_snapshot(root, FORUM, f"https://{FORUM}/tag/blood-test.json", "{}")
    write_snapshot(root, BLOG, f"https://{BLOG}/wp-json/wp/v2/posts?search=x", "[]")
    return root


def run(snapshots: Path) -> tuple[dict, str]:
    out = io.StringIO()
    call_command("demo_unit_gap", snapshots=str(snapshots), stdout=out)
    return json.loads(out.getvalue()), out.getvalue()


# scenario: product-walkthrough::unit-gap-counted-per-source
def test_counts_per_source_show_a_source_without_posts(names, tmp_path):
    report, _ = run(corpus(tmp_path))
    assert report["sources"] == {
        BLOG: {"snapshots": 1, "not_a_topic": 1, "posts": 0},
        FORUM: {"snapshots": 2, "not_a_topic": 1, "posts": 8},
    }


# scenario: product-walkthrough::unit-gap-counted-per-source
def test_any_unit_counts_follow_the_recognizer_rules(names, tmp_path):
    assert Unit.objects.count() == 0
    report, _ = run(corpus(tmp_path))
    assert report["any_unit"] == {
        # alice 2, bob 2, dave's clean table row 2, frank 3; carol's row and
        # erin dropped.
        "cells": 9,
        "one_loinc_code": 8,  # "twin" names two codes
        "unit_fits_property": 4,  # "(note)" is not a mass concentration unit
        "code_unit_groups": 2,
        "poster_series_of_two_or_more": 1,  # alice only; dave has one value
        # Shapes only: "(note)", five units, and frank's value, name and link.
        "unit_token_shapes": {"(a)": 1, "/9/9": 1, "@a": 1, "a/a": 5, "a://a.a/a/a": 1},
        "fitting_unit_tokens": {"mg/dL": 1, "ng/mL": 3},
    }


# scenario: product-walkthrough::unit-gap-counted-per-source
# scenario: product-walkthrough::unit-gap-output-holds-no-poster-text
def test_output_holds_no_poster_and_nothing_is_written(names, tmp_path):
    before = sorted(p.name for p in corpus(tmp_path).rglob("*"))
    rows = LoincTerm.objects.count()
    _, text = run(tmp_path)
    users = ("alice", "bob", "carol", "dave", "erin", "frank")
    assert not any(user in text for user in users)
    assert "/t/42" not in text and '"85"' not in text
    # Poster-written text in the unit slot is not given back either.
    assert not any(leak in text for leak in ("84", "83", "@alice", "note", "/u/"))
    assert sorted(p.name for p in tmp_path.rglob("*")) == before
    assert (LoincTerm.objects.count(), Unit.objects.count()) == (rows, 0)
    assert get_user_model().objects.count() == 0


# scenario: product-walkthrough::unit-gap-counted-per-source
def test_removed_pseudonym_is_not_counted(names, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "demo.management.commands.demo_unit_gap.load_removals",
        lambda: frozenset({"alice"}),
    )
    report, _ = run(corpus(tmp_path))
    assert report["any_unit"]["cells"] == 7
    assert report["sources"][FORUM]["posts"] == 8


SHAPES = [
    ("ng/mL", "a/a"),
    ("/84/83", "/9/9"),
    ("/1.5/12.25", "/9.9/9.9"),
    ("@alice", "@a"),
    ("alice@mail.example", "a@a.a"),
    (LINK, "a://a.a/a/a"),
    ("10*3/uL", "9*9/a"),
    ("(B12)", "(a9)"),
    ("%", "%"),
]


# scenario: product-walkthrough::unit-gap-output-holds-no-poster-text
@pytest.mark.parametrize(("token", "shape"), SHAPES)
def test_token_shape_keeps_no_letter_and_no_digit_of_the_token(token, shape):
    assert token_shape(token) == shape
    assert not any(ch.isalnum() and ch not in "a9" for ch in token_shape(token))


def test_missing_snapshot_directory_is_an_error(tmp_path):
    with pytest.raises(CommandError, match="snapshots directory not found"):
        call_command("demo_unit_gap", snapshots=str(tmp_path / "absent"))


LINES = [
    "ferritin 85 ng/mL",
    " Ferritin: 85 ng/mL. ",
    "ferritin=85ng/mL;",
    "ferritin total 85 ng/mL",
    "ferritin 85",
    "ferritin 85 ng/mL approx",
    "ferritin ~85 ng/mL",
    "ferritin 1,200 ng/mL",
    "ferritin 85 mg/dL",
    "my ferritin 85 ng/mL",
    "ferritin 8 5 ng/mL",
    "",
]


@pytest.mark.parametrize("line", LINES)
def test_candidate_agrees_with_the_recognizer_when_the_unit_is_known(line):
    """With the written token as the only known unit, both read the line alike."""
    analytes = {"ferritin": frozenset({"99999-1"}), "ferritin total": frozenset({"99999-2"})}  # fmt: skip
    found = candidate(line, Terminology(codes_by_name=analytes, units=frozenset()))
    if isinstance(found, Dropped):
        for unit in ("ng/mL", "mg/dL", "approx", "85", "5"):
            assert recognize_line(line, analytes.keys(), [unit]) == found
    else:
        assert isinstance(found, Candidate)
        real = recognize_line(line, analytes.keys(), [found.unit])
        assert isinstance(real, Accepted)
        assert (real.analyte, real.unit) == (found.name, found.unit)

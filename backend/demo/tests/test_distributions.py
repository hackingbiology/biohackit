# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Distributions of accepted records (x05 a3c2); hand-written fixtures only."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.management import call_command

import demo.distributions as module
from demo.distributions import (
    build_distributions,
    lab_distributions,
    therapy_distributions,
)
from demo.extract import listing_queries
from demo.tests.test_extract import (  # noqa: F401  (terminology is a fixture)
    post,
    run,
    terminology,
    write_snapshot,
)
from demo.tests.test_extract_therapies import registry  # noqa: F401

pytestmark = pytest.mark.usefixtures("registry")
LISTINGS = ("/tag/dosing.json", "/c/health/7.json")


def _lab(value, unit="ng/mL", who="alice", code="99999-1", url="u1", site="s1"):
    return {
        "site": site,
        "loinc_code": code,
        "value": value,
        "ucum": unit,
        "pseudonym": who,
        "post_url": url,
    }


def _therapy(dose, who="alice", unit="mg", freq=1, url="u1", site="s1"):
    return {
        "site": site,
        "substance_name": "S",
        "substance_codes": [{"system": "unii", "code": "X"}],
        "dose": dose,
        "ucum": unit,
        "pseudonym": who,
        "post_url": url,
        "timing": {"frequency": freq, "period": 1, "periodUnit": "d"},
    }


# scenario: product-walkthrough::distribution-per-analyte-and-unit
def test_odd_median_one_value_group_and_poster_count():
    rows = [_lab("3", url="a"), _lab("1", who="bob", url="b"), _lab("2", url="c")]
    [entry] = lab_distributions(rows)
    assert (entry["n"], entry["posters"]) == (3, 2)
    assert (entry["min"], entry["median"], entry["max"]) == ("1", "2", "3")
    assert entry["post_urls"] == ["a", "b", "c"]
    [single] = lab_distributions([_lab("7.50")])
    assert (single["n"], single["min"], single["median"], single["max"]) == (
        1,
        "7.50",
        "7.50",
        "7.50",
    )


# scenario: product-walkthrough::distribution-per-analyte-and-unit
def test_same_pseudonym_on_two_sites_counts_as_two_posters():
    rows = [_lab("1", site="a"), _lab("2", site="b"), _lab("3", site="a")]
    [entry] = lab_distributions(rows)
    assert (entry["n"], entry["posters"]) == (3, 2)
    [dose] = therapy_distributions([_therapy("5", site="a"), _therapy("6", site="b")])
    assert dose["posters"] == 2


# scenario: product-walkthrough::distribution-per-analyte-and-unit
def test_even_median_is_exact_decimal_without_float_drift():
    [entry] = lab_distributions([_lab("0.1"), _lab("0.2"), _lab("0.3"), _lab("0.7")])
    assert entry["median"] == "0.25"
    [pair] = lab_distributions([_lab("0.1"), _lab("0.2")])
    assert pair["median"] == "0.15"
    assert Decimal(pair["median"]) == Decimal("0.15")


# scenario: product-walkthrough::distribution-per-analyte-and-unit
def test_units_and_codes_are_never_mixed():
    rows = [_lab("5"), _lab("50", unit="mg/dL"), _lab("9", code="99999-2")]
    keys = [(e["loinc_code"], e["ucum"]) for e in lab_distributions(rows)]
    assert keys == [("99999-1", "mg/dL"), ("99999-1", "ng/mL"), ("99999-2", "ng/mL")]


# scenario: product-walkthrough::distribution-per-therapy-dose
def test_therapy_groups_split_by_unit_and_timing():
    rows = [
        _therapy("5"),
        _therapy("7", who="bob"),
        _therapy("5", unit="ug"),
        _therapy("5", freq=2),
    ]
    groups = therapy_distributions(rows)
    assert len(groups) == 3
    daily_mg = next(
        g for g in groups if g["ucum"] == "mg" and g["timing"]["frequency"] == 1
    )
    assert (daily_mg["n"], daily_mg["posters"], daily_mg["median"]) == (2, 2, "6")


def test_distribution_source_has_no_float():
    assert "float(" not in Path(module.__file__).read_text(encoding="utf-8")


def _listing(root, path, *, tamper=False, missing=False):
    """Append one listing snapshot (valid, hash-tampered, or file absent)."""
    source_dir = root / "forum.example"
    url = f"https://forum.example{path}?page=0"
    body = json.dumps({"topic_list": {"topics": [], "path": path}})
    sha = hashlib.sha256(body.encode()).hexdigest()
    name = f"{sha[:16]}.json"
    if not missing:
        stored = "0" * 64 if tamper else sha
        record = {"url": url, "sha256": stored, "body": body}
        (source_dir / name).write_text(json.dumps(record), encoding="utf-8")
    entry = {
        "url": url,
        "file": name,
        "sha256": "0" * 64 if tamper else sha,
        "fetched_at": "2026-12-09T10:00:00Z",
    }
    with (source_dir / "index.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def _write_with_listings(root, posts):
    write_snapshot(root, posts)
    for path in LISTINGS:
        _listing(root, path)


# scenario: product-walkthrough::distribution-carries-corpus-provenance
def test_unverified_listings_are_not_listed_as_queries(tmp_path):
    root = tmp_path / "snap"
    write_snapshot(root, [post(1, "alice", "<p>synthetic ferritin 1 ng/mL</p>")])
    _listing(root, "/tag/ok.json")
    _listing(root, "/tag/missing.json", missing=True)
    _listing(root, "/tag/tampered.json", tamper=True)
    assert listing_queries(root) == ["/tag/ok.json"]


def _distributions(tmp_path, html_by_user):
    posts = [post(i + 1, u, h) for i, (u, h) in enumerate(html_by_user)]
    _write_with_listings(tmp_path / "snap", posts)
    out = tmp_path / "data" / "records.json"
    run(tmp_path / "snap", out)
    return json.loads(out.with_suffix(".distributions.json").read_text())


# scenario: product-walkthrough::distribution-carries-corpus-provenance
def test_corpus_block_lists_sources_queries_counts_and_dates(tmp_path):
    data = _distributions(
        tmp_path,
        [("alice", "<p>synthetic ferritin 10 ng/mL</p><p>synthrapa 5 mg daily</p>")],
    )
    corpus = data["corpus"]
    assert corpus["sources"] == ["forum.example"]
    assert corpus["queries"] == sorted(LISTINGS)
    assert (corpus["snapshots"], corpus["posts"]) == (1 + len(LISTINGS), 1)
    assert corpus["first_post_date"] == corpus["last_post_date"] == "2026-03-01"
    assert data["analytes"][0]["n"] == 1 and data["therapies"][0]["n"] == 1
    for entry in data["analytes"] + data["therapies"]:
        low, mid, high = (Decimal(entry[k]) for k in ("min", "median", "max"))
        assert entry["n"] >= 1 and low <= mid <= high


# scenario: product-walkthrough::reproducible-dataset
def test_distribution_file_is_byte_identical_across_runs(tmp_path):
    posts = [
        post(1, "alice", "<p>synthetic ferritin 10 ng/mL</p>"),
        post(2, "bob", "<p>synthrapa 5 mg daily</p>"),
    ]
    _write_with_listings(tmp_path / "snap", posts)
    run(tmp_path / "snap", tmp_path / "x" / "a.json")
    run(tmp_path / "snap", tmp_path / "y" / "a.json")
    first = (tmp_path / "x" / "a.distributions.json").read_bytes()
    assert first == (tmp_path / "y" / "a.distributions.json").read_bytes()
    assert b'"n": 1' in first
    assert b"@" not in first and b"avatar" not in first


def test_distributions_out_option(tmp_path):
    posts = [post(1, "alice", "<p>synthetic ferritin 1 ng/mL</p>")]
    write_snapshot(tmp_path / "snap", posts)
    target = tmp_path / "elsewhere" / "d.json"
    call_command(
        "extract_demo",
        snapshots=str(tmp_path / "snap"),
        out=str(tmp_path / "o.json"),
        distributions_out=str(target),
        summary=str(tmp_path / "s.json"),
    )
    assert json.loads(target.read_text())["analytes"][0]["median"] == "1"


# scenario: product-walkthrough::takedown
def test_removed_pseudonym_never_reaches_a_distribution(tmp_path, monkeypatch):
    removals = tmp_path / "removals.txt"
    removals.write_text("BOB\n", encoding="utf-8")
    monkeypatch.setattr("demo.extract.REMOVALS_FILE", removals)
    data = _distributions(
        tmp_path,
        [
            ("alice", "<p>synthetic ferritin 10 ng/mL</p><p>synthrapa 5 mg daily</p>"),
            ("bob", "<p>synthetic ferritin 99 ng/mL</p><p>synthrapa 9 mg daily</p>"),
        ],
    )
    text = json.dumps(data)
    assert "bob" not in text and "/t/42/2" not in text
    assert [(e["n"], e["max"]) for e in data["analytes"]] == [(1, "10")]
    assert [(e["n"], e["max"]) for e in data["therapies"]] == [(1, "5")]


def test_build_distributions_embeds_corpus_unchanged():
    corpus = {"sources": ["s"], "queries": ["/tag/t.json"]}
    assert build_distributions([], [], corpus) == {
        "corpus": corpus,
        "analytes": [],
        "therapies": [],
    }

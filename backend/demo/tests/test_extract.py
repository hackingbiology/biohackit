# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Extractor tests: hand-written snapshots, SYNTHETIC terminology, no network."""

import hashlib
import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest
from django.core.management import call_command

from demo.extract import (
    REASON_HASH_MISMATCH,
    REASON_REMOVED,
    REASON_UNIT_PROPERTY,
    post_text,
)
from demo.patterns import REASON_AMBIGUOUS_ANALYTE, REASON_NO_EXACT_MATCH
from terminology.models import LoincConsumerName, LoincTerm, Source, Unit

ROOT = Path(__file__).resolve().parents[3]
TOPIC_URL = "https://forum.example/t/42"


@pytest.fixture
def terminology(db):
    source = Source.objects.create(
        name="SYNTHETIC",
        version="1",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 12, 10),
    )

    def term(num: str, component: str, **extra: str) -> LoincTerm:
        return LoincTerm.objects.create(
            loinc_num=num,
            component=component,
            source=source,
            **{"status": "ACTIVE", "property": "MCnc", **extra},
        )

    term("99999-1", "Synthetic ferritin")
    term("99999-2", "Synthetic ldl")
    term("99999-3", "Twin", short_name="Twin A")
    term("99999-4", "Twin", short_name="Twin B")
    term("99999-5", "Synthetic molar", property="SCnc")
    term("99999-6", "Synthetic retired", status="DEPRECATED")
    LoincConsumerName.objects.create(
        term=LoincTerm.objects.get(loinc_num="99999-2"),
        consumer_name="Bad cholesterol",
        source=source,
    )
    for ucum in ("ng/mL", "mg/dL"):
        Unit.objects.create(ucum_code=ucum, display=ucum, source=source)


def post(number: int, user: str, cooked: str, day: str = "2026-03-01T10:00:00Z"):
    return {
        "post_number": number,
        "username": user,
        "created_at": day,
        "cooked": cooked,
    }


def write_snapshot(
    root: Path, posts: list[dict], *, url: str = TOPIC_URL + ".json", tamper=False
) -> str:
    source_dir = root / "forum.example"
    source_dir.mkdir(parents=True, exist_ok=True)
    body = json.dumps({"post_stream": {"posts": posts}})
    sha = hashlib.sha256(body.encode()).hexdigest()
    name = f"{sha[:16]}.json"
    stored = sha if not tamper else "0" * 64
    snapshot = {"url": url, "sha256": stored, "body": body}
    (source_dir / name).write_text(json.dumps(snapshot), encoding="utf-8")
    entry = {
        "url": url,
        "final_url": url,
        "fetched_at": "2026-12-09T10:00:00Z",
        "sha256": sha if not tamper else "0" * 64,
        "http_status": 200,
        "file": name,
    }
    with (source_dir / "index.jsonl").open("a", encoding="utf-8") as index:
        index.write(json.dumps(entry) + "\n")
    return sha


def run(snapshots: Path, out: Path) -> tuple[list[dict], dict]:
    summary = out.parent.parent / (out.stem + ".summary")
    call_command(
        "extract_demo", snapshots=str(snapshots), out=str(out), summary=str(summary)
    )
    return json.loads(out.read_text()), json.loads(summary.read_text())


POSTS = [
    post(1, "alice", "<p>synthetic ferritin 85 ng/mL</p><p>bad cholesterol: 120 mg/dL</p>"),
    post(2, "bob", "<p>twin 5 ng/mL</p><p>mystery 3 ng/mL</p>"),
    post(3, "carol", "<table><tr><td>synthetic ferritin 9 ng/mL</td><td>approx.</td></tr></table>"),
    post(4, "dave", "<aside class='quote'><blockquote>synthetic ferritin 1 ng/mL</blockquote></aside>"),
]  # fmt: skip


# scenario: product-walkthrough::table-line-with-a-qualifier-cell-dropped
def test_table_row_with_qualifier_cell_gives_no_record(terminology, tmp_path):
    write_snapshot(tmp_path, POSTS)
    records, summary = run(tmp_path, tmp_path / "out.json")
    assert "carol" not in {r["pseudonym"] for r in records}
    assert summary["skipped"][REASON_NO_EXACT_MATCH] >= 1


# scenario: product-walkthrough::analyte-mapped-to-one-loinc-code
def test_analyte_and_consumer_name_map_to_one_loinc_code(terminology, tmp_path):
    sha = write_snapshot(tmp_path, POSTS)
    records, _ = run(tmp_path, tmp_path / "out.json")
    assert [
        (r["pseudonym"], r["loinc_code"], r["value"], r["ucum"]) for r in records
    ] == [
        ("alice", "99999-1", "85", "ng/mL"),
        ("alice", "99999-2", "120", "mg/dL"),
    ]
    assert {r["snapshot_sha256"] for r in records} == {sha}


# scenario: product-walkthrough::ambiguous-or-unknown-analyte-dropped
def test_ambiguous_and_unknown_analytes_are_counted_not_guessed(terminology, tmp_path):
    write_snapshot(tmp_path, POSTS)
    records, summary = run(tmp_path, tmp_path / "out.json")
    assert "bob" not in {r["pseudonym"] for r in records}
    assert summary["skipped"][REASON_AMBIGUOUS_ANALYTE] == 1
    assert summary["skipped"][REASON_NO_EXACT_MATCH] >= 1


# scenario: product-walkthrough::record-carries-provenance
def test_every_record_carries_provenance_and_passes_the_dataset_check(
    terminology, tmp_path
):
    write_snapshot(tmp_path / "snap", POSTS)
    out_dir = tmp_path / "data"
    records, summary = run(tmp_path / "snap", out_dir / "records.json")
    assert records
    for record in records:
        assert record["post_url"] == f"{TOPIC_URL}/{1}"
        assert record["post_date"] == "2026-03-01"
        assert len(record["snapshot_sha256"]) == 64
        assert set(record) >= {"loinc_code", "value", "ucum", "pseudonym"}
    assert summary["corpus"]["posts"] == 4
    assert summary["corpus"]["first_post_date"] == "2026-03-01"
    spec = importlib.util.spec_from_file_location(
        "check_dataset", ROOT / "tools/demo/check_dataset.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.main(["check", str(out_dir), str(tmp_path / "none.txt")]) == 0


# scenario: product-walkthrough::reproducible-dataset
def test_two_runs_give_byte_identical_output(terminology, tmp_path):
    write_snapshot(tmp_path / "snap", POSTS)
    run(tmp_path / "snap", tmp_path / "a.json")
    run(tmp_path / "snap", tmp_path / "b.json")
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()
    assert (tmp_path.parent / "a.summary").read_bytes() == (
        tmp_path.parent / "b.summary"
    ).read_bytes()


# scenario: product-walkthrough::takedown
def test_removed_pseudonym_is_skipped(terminology, tmp_path, monkeypatch):
    removals = tmp_path / "removals.txt"
    removals.write_text("# note\nALICE\n", encoding="utf-8")
    monkeypatch.setattr("demo.extract.REMOVALS_FILE", removals)
    write_snapshot(tmp_path / "snap", POSTS)
    records, summary = run(tmp_path / "snap", tmp_path / "out.json")
    assert records == []
    assert summary["skipped"][REASON_REMOVED] == 1


# scenario: product-walkthrough::record-carries-provenance
def test_tampered_snapshot_writes_no_record(terminology, tmp_path):
    write_snapshot(tmp_path / "snap", POSTS, tamper=True)
    records, summary = run(tmp_path / "snap", tmp_path / "out.json")
    assert records == []
    assert summary["skipped"][REASON_HASH_MISMATCH] == 1


# scenario: product-walkthrough::any-other-content-dropped
def test_post_text_keeps_table_cells_on_one_line_and_skips_quotes():
    html = (
        "<p>a</p><table><tr><td>x</td><td>y</td></tr></table><blockquote>q</blockquote>"
    )
    lines = post_text(html).split("\n")
    assert "|x||y|" in lines
    assert "q" not in lines


def _records_for(tmp_path, html: str):
    write_snapshot(tmp_path / "snap", [post(1, "alice", html)])
    return run(tmp_path / "snap", tmp_path / "out.json")


# scenario: product-walkthrough::table-line-with-a-qualifier-cell-dropped
@pytest.mark.parametrize(
    "html",
    [
        "<table><tr><td>synthetic ferritin 9 ng/mL<br></td><td>approx.</td></tr></table>",
        "<table><tr><td><p>approx.</p></td><td>synthetic ferritin 9 ng/mL</td></tr></table>",
        "<table><tr><td><div>synthetic ferritin 9 ng/mL</div></td><td><li>&lt;</li></td></tr></table>",
    ],
)
def test_block_tags_inside_a_cell_do_not_split_the_row(terminology, tmp_path, html):
    records, _ = _records_for(tmp_path, html)
    assert records == []


# scenario: product-walkthrough::table-line-with-a-qualifier-cell-dropped
def test_discourse_newlines_between_table_tags_do_not_split_the_row(
    terminology, tmp_path
):
    html = (
        "<table>\n<thead>\n<tr>\n<th>a</th>\n</tr>\n</thead>\n<tbody>\n<tr>\n"
        "<td>synthetic ferritin 9 ng/mL</td>\n<td>approx.</td>\n</tr>\n</tbody>\n</table>"
    )
    records, _ = _records_for(tmp_path, html)
    assert records == []


# scenario: product-walkthrough::any-other-content-dropped
@pytest.mark.parametrize(
    "html",
    [
        "<p>synthetic ferritin 9 ng/mL <img src='x.png' class='emoji'></p>",
        "<p><s>synthetic ferritin 9 ng/mL</s></p>",
        "<p>synthetic ferritin <del>9</del> ng/mL</p>",
        "<p>synthetic ferritin 9 ng/mL<sup>1</sup></p>",
    ],
)
def test_images_and_struck_text_drop_the_line(terminology, tmp_path, html):
    records, _ = _records_for(tmp_path, html)
    assert records == []


# scenario: product-walkthrough::analyte-mapped-to-one-loinc-code
def test_unit_must_fit_the_loinc_property(terminology, tmp_path):
    html = "<p>synthetic molar 5 ng/mL</p><p>synthetic ferritin 5 ng/mL</p>"
    records, summary = _records_for(tmp_path, html)
    assert [r["loinc_code"] for r in records] == ["99999-1"]
    assert summary["skipped"][REASON_UNIT_PROPERTY] == 1


# scenario: product-walkthrough::analyte-mapped-to-one-loinc-code
def test_deprecated_loinc_terms_are_not_mapping_targets(terminology, tmp_path):
    records, summary = _records_for(tmp_path, "<p>synthetic retired 5 ng/mL</p>")
    assert records == []
    assert summary["skipped"][REASON_NO_EXACT_MATCH] == 1

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Therapy records from crawl snapshots (x05 a3c1); fixtures only, no network."""

import importlib.util
import json
from datetime import UTC, datetime

import pytest
from django.contrib.auth import get_user_model

from demo.extract import REASON_HASH_MISMATCH, REASON_REMOVED
from demo.patterns import REASON_AMBIGUOUS_SUBSTANCE, REASON_NO_EXACT_MATCH
from demo.tests.test_extract import (  # noqa: F401  (terminology is a fixture)
    ROOT,
    TOPIC_URL,
    post,
    run,
    terminology,
    write_snapshot,
)
from substances.models import Substance, SubstanceCode, SubstanceSynonym
from terminology.models import Source, Unit

REVIEWED = datetime(2026, 12, 10, tzinfo=UTC)


def _synonym(substance, name, reviewed=True, reviewer=None):
    return SubstanceSynonym.objects.create(
        substance=substance,
        name=name,
        normalised_name=name.lower(),
        language="en",
        source="test",
        reviewed_at=REVIEWED if reviewed else None,
        reviewer=reviewer,
    )


@pytest.fixture
def registry(terminology):  # noqa: F811
    source = Source.objects.get(name="SYNTHETIC")
    for ucum in ("mg", "ug", "[iU]"):
        Unit.objects.create(ucum_code=ucum, display=ucum, source=source)
    rapa = Substance.objects.create(name="Synthrapa")
    other = Substance.objects.create(name="Synthother")
    reviewer = get_user_model().objects.create_user("rev", password="x")
    SubstanceCode.objects.create(
        substance=rapa,
        system="unii",
        code="TESTCODE",
        source="fixture",
        fetched_on=REVIEWED.date(),
    )
    _synonym(rapa, "Synthsiro", reviewer=reviewer)
    _synonym(rapa, "Twinname", reviewer=reviewer)
    _synonym(other, "Twinname", reviewer=reviewer)
    _synonym(other, "Unreviewed", reviewed=False)
    _synonym(other, "Norev")  # reviewed_at set but no reviewer: not resolvable
    return rapa


def _therapies_for(tmp_path, html: str, *, tamper=False):
    write_snapshot(tmp_path / "snap", [post(1, "alice", html)], tamper=tamper)
    out = tmp_path / "data" / "records.json"
    _, summary = run(tmp_path / "snap", out)
    return json.loads(out.with_suffix(".therapies.json").read_text()), summary


# scenario: product-walkthrough::therapy-line-accepted
def test_therapy_line_becomes_a_record_with_provenance(registry, tmp_path):
    html = "<p>synthrapa: 5 mg every other day</p><p>Synthsiro 2 ug twice daily</p>"
    sha = write_snapshot(tmp_path / "snap", [post(1, "alice", html)])
    out = tmp_path / "data" / "records.json"
    run(tmp_path / "snap", out)
    therapies = json.loads(out.with_suffix(".therapies.json").read_text())
    assert [(t["dose"], t["ucum"], t["timing"]) for t in therapies] == [
        ("2", "ug", {"frequency": 2, "period": 1, "periodUnit": "d"}),
        ("5", "mg", {"frequency": 1, "period": 2, "periodUnit": "d"}),
    ]
    for record in therapies:
        assert record["substance_id"] == registry.id
        assert record["substance_name"] == "Synthrapa"
        assert record["substance_codes"] == [
            {
                "system": "unii",
                "code": "TESTCODE",
                "source": "fixture",
                "fetched_on": "2026-12-10",
                "provisional": True,
            }
        ]
        assert record["pseudonym"] == "alice"
        assert record["post_url"] == f"{TOPIC_URL}/1"
        assert record["post_date"] == "2026-03-01"
        assert record["snapshot_hash"] == record["snapshot_sha256"] == sha


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
@pytest.mark.parametrize(
    "line",
    [
        "synthrapa ~5 mg daily",
        "synthrapa 5-6 mg weekly",
        "synthrapa 5 mg weekly?",
        "about 5 mg",
        "synthrapa 5 mg fortnightly",
        "synthrapa 5 [iU] daily",
        "synthrapa 5 mg daily",
    ],
)
def test_therapy_line_with_other_content_gives_no_record(registry, tmp_path, line):
    therapies, summary = _therapies_for(tmp_path, f"<p>{line}</p>")
    assert therapies == []
    assert sum(summary["therapy_skipped"].values()) == 1


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
def test_therapy_in_quoted_text_gives_no_record(registry, tmp_path):
    therapies, _ = _therapies_for(
        tmp_path, "<blockquote>synthrapa 5 mg daily</blockquote>"
    )
    assert therapies == []


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
def test_therapy_in_a_tampered_snapshot_gives_no_record(registry, tmp_path):
    therapies, summary = _therapies_for(
        tmp_path, "<p>synthrapa 5 mg daily</p>", tamper=True
    )
    assert therapies == []
    assert summary["skipped"][REASON_HASH_MISMATCH] == 1


# scenario: product-walkthrough::therapy-line-any-other-content-dropped
def test_therapy_of_a_removed_pseudonym_gives_no_record(
    registry, tmp_path, monkeypatch
):
    removals = tmp_path / "removals.txt"
    removals.write_text("ALICE\n", encoding="utf-8")
    monkeypatch.setattr("demo.extract.REMOVALS_FILE", removals)
    therapies, summary = _therapies_for(tmp_path, "<p>synthrapa 5 mg daily</p>")
    assert therapies == []
    assert summary["therapy_skipped"][REASON_REMOVED] == 1


# scenario: product-walkthrough::ambiguous-or-unknown-substance-dropped
def test_ambiguous_unknown_and_unreviewed_names_are_counted_not_guessed(
    registry, tmp_path
):
    html = (
        "<p>twinname 5 mg daily</p><p>mystery 5 mg daily</p>"
        "<p>unreviewed 5 mg daily</p><p>norev 5 mg daily</p>"
    )
    therapies, summary = _therapies_for(tmp_path, html)
    assert therapies == []
    assert summary["therapy_skipped"] == {
        REASON_AMBIGUOUS_SUBSTANCE: 1,
        REASON_NO_EXACT_MATCH: 3,
    }


# scenario: product-walkthrough::reproducible-dataset
def test_therapy_output_is_byte_identical_across_runs(registry, tmp_path):
    html = "<p>synthrapa 5 mg daily</p><p>synthsiro 1 ug weekly</p>"
    write_snapshot(tmp_path / "snap", [post(1, "alice", html)])
    run(tmp_path / "snap", tmp_path / "x" / "a.json")
    run(tmp_path / "snap", tmp_path / "y" / "a.json")
    first = (tmp_path / "x" / "a.therapies.json").read_bytes()
    assert first == (tmp_path / "y" / "a.therapies.json").read_bytes()
    assert first != b"[]\n"


# scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
@pytest.mark.parametrize(
    "record",
    [
        {"post_url": "u", "snapshot_hash": "h", "note": "mail me at a@example.org"},
        {"post_url": "u", "snapshot_hash": "h", "img": "https://x/avatar/1.png"},
        {"pseudonym": "alice", "value": "5"},
    ],
    ids=["email", "avatar-url", "no-provenance"],
)
def test_dataset_check_fails_and_names_the_file(tmp_path, capsys, record):
    spec = importlib.util.spec_from_file_location(
        "check_dataset", ROOT / "tools/demo/check_dataset.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = tmp_path / "data"
    data.mkdir()
    (data / "bad.json").write_text(json.dumps([record]), encoding="utf-8")
    assert module.main(["check", str(data), str(tmp_path / "none.txt")]) == 1
    assert "bad.json" in capsys.readouterr().out

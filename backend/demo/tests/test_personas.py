# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Persona generator (x05 a4a); hand-written fixtures only, no network, no DB."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from demo.distributions import build_distributions
from demo.extract import dumps
from demo.personas import PERSONAS, build_personas

CORPUS = {"first_post_date": "2024-01-01", "last_post_date": "2024-03-01"}
NONE: frozenset[str] = frozenset()


def lab(value, who, day, code="1-1", unit="ng/mL"):
    return {
        "site": "s",
        "loinc_code": code,
        "value": value,
        "ucum": unit,
        "pseudonym": who,
        "post_url": f"https://x.org/t/{who}/{day}",
        "post_date": day,
        "snapshot_hash": "ab" * 32,
    }


def dose(value, who, day):
    return {
        "site": "s",
        "substance_name": "Sub",
        "substance_codes": [{"system": "unii", "code": "X"}],
        "dose": value,
        "ucum": "mg",
        "timing": {"frequency": 1, "period": 1, "periodUnit": "d"},
        "pseudonym": who,
        "post_url": f"https://x.org/t/{who}/{day}",
        "post_date": day,
        "snapshot_hash": "cd" * 32,
    }


LABS = [
    lab("10.5", "Alice", "2024-01-05"),
    lab("12.25", "Alice", "2024-02-05"),
    lab("30", "bob", "2024-01-10"),
    lab("7", "carol", "2024-01-11", code="2-2", unit="mg/dL"),
    lab("9", "dave", "2024-01-12", code="2-2", unit="mg/dL"),
]
DOSES = [dose("5", "Alice", "2024-01-05")]


def dists(labs=LABS, doses=DOSES, corpus=CORPUS):
    return build_distributions(labs, doses, corpus)


def build(seed=1, removals=NONE, labs=LABS, doses=DOSES, distributions=None):
    return build_personas(
        labs, doses, distributions or dists(labs, doses), removals, seed
    )


def points(data, persona, code):
    [series] = [s for s in data["personas"][persona]["labs"] if s["loinc_code"] == code]
    return series["points"]


def walk(node):
    if isinstance(node, float):
        raise AssertionError("float in output")
    if isinstance(node, dict):
        for v in node.values():
            walk(v)
    if isinstance(node, list):
        for v in node:
            walk(v)


def test_three_personas_with_q841_roles_and_no_float():
    data = build()
    assert [p["id"] for p in data["personas"]] == [r for r, _, _ in PERSONAS]
    assert len(data["personas"]) == 3
    text = dumps(data)
    assert not any(k in text for k in ("avatar", "@"))
    walk(json.loads(text))


def test_same_seed_is_byte_identical_and_other_seed_changes_samples_only():
    # scenario: product-walkthrough::reproducible-dataset
    assert dumps(build(1)) == dumps(build(1))
    a, b = build(1), build(2)
    assert a != b
    for p in range(3):
        for sa, sb in zip(a["personas"][p]["labs"], b["personas"][p]["labs"]):
            assert [x["date"] for x in sa["points"]] == [
                x["date"] for x in sb["points"]
            ]
            for x, y in zip(sa["points"], sb["points"]):
                if x["provenance"]["kind"] == "post":
                    assert x == y


def test_real_series_keeps_attribution_and_gaps_are_sampled():
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    # scenario: product-walkthrough::real-series-preferred-with-attribution
    # scenario: product-walkthrough::gaps-filled-by-seeded-sampling
    data = build()
    real = points(data, 0, "1-1")
    assert [x["value"] for x in real] == ["10.5", "12.25"]
    assert real[0]["provenance"] == {
        "kind": "post",
        "pseudonym": "Alice",
        "site": "s",
        "post_url": "https://x.org/t/Alice/2024-01-05",
        "post_date": "2024-01-05",
        "snapshot_hash": "ab" * 32,
    }
    gap = points(data, 0, "2-2")  # no poster has two values: sampled
    assert len(gap) == 4
    assert gap[0]["date"] == "2024-01-01" and gap[-1]["date"] == "2024-03-01"
    assert gap[0]["provenance"]["note"] == "sampled from distribution 2-2/mg/dL"


@pytest.mark.parametrize("seed", range(60))
def test_sampled_values_stay_within_observed_range(seed):
    # scenario: product-walkthrough::values-within-observed-ranges
    data = build(seed)
    for persona in data["personas"]:
        for series in persona["labs"]:
            if series["loinc_code"] == "2-2":
                for x in series["points"]:
                    assert Decimal("7") <= Decimal(x["value"]) <= Decimal("9")


def test_takedown_leaves_no_trace_case_insensitive():
    # scenario: product-walkthrough::takedown
    data = build(removals=frozenset({"alice"}))
    assert "alice" not in dumps(data).lower()
    # the removed poster no longer shapes ranges: 1-1 is one value, sampled
    sampled = points(data, 0, "1-1")
    assert {x["provenance"]["kind"] for x in sampled} == {"sampled"}
    assert all(Decimal(x["value"]) == Decimal("30") for x in sampled)
    assert data["personas"][0]["therapies"] == []


def test_nothing_is_invented_without_a_usable_distribution():
    data = build(labs=[], doses=[])
    assert all(not p["labs"] and not p["therapies"] for p in data["personas"])
    entry = {"loinc_code": "1-1", "ucum": "x", "n": 0, "min": "1", "max": "2"}
    bad = {"corpus": CORPUS, "analytes": [entry], "therapies": 3}
    out = build(distributions=bad)
    assert all(not p["labs"] and not p["therapies"] for p in out["personas"])


def test_no_window_means_no_sampled_series():
    data = build(distributions=dists(corpus={}))
    assert points(data, 0, "1-1")  # the real series survives
    assert not [s for s in data["personas"][0]["labs"] if s["loinc_code"] == "2-2"]


def test_takedown_matches_names_whose_casefold_differs_from_lower():
    # scenario: product-walkthrough::takedown
    labs = [lab("1", "Straße", "2024-01-05"), lab("2", "Straße", "2024-01-06")]
    data = build(labs=labs, doses=[], removals=frozenset({"straße"}))
    assert "straße" not in dumps(data).casefold()
    assert "strasse" not in dumps(data).casefold()


def test_same_pseudonym_on_two_sites_is_two_series():
    # scenario: product-walkthrough::real-series-preferred-with-attribution
    other = {**lab("99", "Alice", "2024-01-07"), "site": "t"}
    labs = [lab("10.5", "Alice", "2024-01-05"), other]
    data = build(labs=labs, doses=[])
    real = [x for x in points(data, 0, "1-1") if x["provenance"]["kind"] == "post"]
    assert real == []  # one value per (site, pseudonym): no series, so sampled


def test_therapy_real_record_keeps_attribution():
    # scenario: product-walkthrough::data-beyond-the-pseudonym-in-the-demo-dataset
    [t] = build()["personas"][0]["therapies"]
    assert t["dose"] == "5" and t["provenance"]["pseudonym"] == "Alice"
    assert t["provenance"]["snapshot_hash"] == "cd" * 32


def test_therapy_without_record_is_sampled_within_range():
    # scenario: product-walkthrough::values-within-observed-ranges
    dist = {**dists(), "analytes": []}
    dist["therapies"] = [{**dists()["therapies"][0], "min": "2", "max": "4"}]
    for seed in range(30):
        [t] = build(seed, doses=[], distributions=dist)["personas"][0]["therapies"]
        assert Decimal("2") <= Decimal(t["dose"]) <= Decimal("4")
        assert t["provenance"]["kind"] == "sampled"


def test_build_personas_command_is_reproducible(tmp_path: Path):
    # scenario: product-walkthrough::reproducible-dataset
    paths = {}
    for name, data in (
        ("records", LABS),
        ("therapies", DOSES),
        ("distributions", dists()),
    ):
        paths[name] = tmp_path / f"{name}.json"
        paths[name].write_text(dumps(data), encoding="utf-8")
    outs = [tmp_path / "a.json", tmp_path / "b.json"]
    for out in outs:
        call_command(
            "build_personas",
            records=str(paths["records"]),
            therapies=str(paths["therapies"]),
            distributions=str(paths["distributions"]),
            seed=3,
            out=str(out),
        )
    assert outs[0].read_bytes() == outs[1].read_bytes()
    assert json.loads(outs[0].read_text())["seed"] == 3


def _run_command(tmp_path: Path, files: dict[str, str | None]) -> None:
    paths = {}
    for name, text in files.items():
        paths[name] = tmp_path / f"{name}.json"
        if text is not None:
            paths[name].write_text(text, encoding="utf-8")
    call_command(
        "build_personas",
        records=str(paths["records"]),
        therapies=str(paths["therapies"]),
        distributions=str(paths["distributions"]),
        out=str(tmp_path / "o.json"),
    )


def test_command_rejects_missing_file(tmp_path: Path):
    with pytest.raises(CommandError, match="not found"):
        _run_command(
            tmp_path, {"records": None, "therapies": "[]", "distributions": "{}"}
        )


def test_command_rejects_invalid_json(tmp_path: Path):
    with pytest.raises(CommandError, match="not valid JSON"):
        _run_command(
            tmp_path, {"records": "{", "therapies": "[]", "distributions": "{}"}
        )


def test_command_rejects_wrong_shapes(tmp_path: Path):
    with pytest.raises(CommandError, match="arrays"):
        _run_command(
            tmp_path, {"records": "{}", "therapies": "[]", "distributions": "{}"}
        )
    with pytest.raises(CommandError, match="object"):
        _run_command(
            tmp_path, {"records": "[]", "therapies": "[]", "distributions": "[]"}
        )

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The analytes of the first set as reference rows (MVP1 task 0.2 part 1), on invented
codes. The committed file is checked for its form, its sources and its ties only."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from core.models import Biomarker, LabResult
from demo.load import SYNTHETIC_SOURCE
from terminology import seed_loader
from terminology.first_set import (
    FIRST_SET_FILE,
    LEFT_OUT_FILE,
    read_first_set,
    read_left_out,
)
from terminology.models import LoincTerm, Source, Unit
from tests.test_synthetic_demo_data import dataset
from tests.test_synthetic_demo_data import write as write_personas

SOURCE = {
    "name": "TEST FIXTURE",
    "version": "1",
    "licence": "TEST LICENCE",
    "url": "https://example.invalid/fixture",
    "retrieved_at": "2026-01-01",
}
# The personas that staging loads.
DEMO_DATASET = Path(__file__).resolve().parents[2] / "data" / "demo" / "personas.json"
# What the tasks asked to examine: each one is loaded or left out with its reason.
FIRST_BATCH = {
    "HbA1c",
    "glucose",
    "HDL",
    "LDL",
    "triglycerides",
    "ApoB",
    "creatinine",
    "ALT",
    "high-sensitivity CRP",
    "ferritin",
    "vitamin D",
    "TSH",
    "testosterone",
    "CK",
    "B12",
}
SECOND_BATCH = {
    "insulin",
    "Lp(a)",
    "AST",
    "GGT",
    "bilirubin",
    "alkaline phosphatase",
    "albumin",
    "cystatin C",
    "urea",
    "uric acid",
    "iron",
    "homocysteine",
    "folate",
    "sodium",
    "potassium",
    "calcium",
    "magnesium",
    "zinc",
    "T4",
    "T3",
    "estradiol",
    "IGF-1",
    "PSA",
}
# Calculated, in urine or measured on the body: part 2b of task 0.2.
NOT_EXAMINED = {
    "HOMA-IR",
    "eGFR",
    "urine albumin/creatinine",
    "weight",
    "waist",
    "resting pulse",
}
WITHOUT_CODE = "analytes without a verified code: "
Row = dict[str, Any]


def unit(code: str = "mg/L") -> Row:
    fields = {"ucum_code": code, "display": f"reviewed {code}"}
    return {"model": "unit", "source": SOURCE, "fields": fields}


def analyte(tie: str = "Marker B", code: str = "9999-1", **changes: Any) -> Row:
    fields = {
        "analyte": tie,
        "loinc_code": code,
        "name": f"Reviewed {tie}",
        "long_name": f"INVENTED long name of {tie}",
        "unit": "mg/L",
        **changes,
    }
    return {"model": "biomarker", "source": SOURCE, "fields": fields}


@pytest.fixture(autouse=True)
def invented_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, settings: Any
) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    indicators = [
        {"name": name, "area": "X", "analytes": [name], "reason": None}
        for name in ("Marker B", "Marker C", "Marker D")
    ]
    wanted = {
        "source": "https://example.org/list",
        "indicators": indicators,
        "substances": [],
    }
    left_out = {
        "source": "https://example.org/reasons",
        "otherwise": "nobody looked",
        "analytes": [{"name": "Marker C", "reason": "two codes fit"}],
    }
    folder = tmp_path / "data"
    folder.mkdir()
    for constant, content in (
        ("FIRST_SET_FILE", wanted),
        ("LEFT_OUT_FILE", left_out),
    ):
        path = folder / f"{constant.lower()}.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        monkeypatch.setattr(f"terminology.first_set.{constant}", path)


@pytest.fixture
def seed(tmp_path: Path) -> Path:
    folder = tmp_path / "seed"
    folder.mkdir()
    return folder


def run(seed: Path, *rows: Row) -> None:
    (seed / "a.json").write_text(json.dumps({"rows": rows}), encoding="utf-8")
    call_command("seed_reference", dir=str(seed))


def stored() -> list[Row]:
    return list(Biomarker.objects.order_by("pk").values())


def without_code(output: str) -> str:
    (line,) = [x for x in output.splitlines() if x.startswith(WITHOUT_CODE)]
    return line.removeprefix(WITHOUT_CODE)


# scenario: terminology-reference-data::an-indicator-without-a-verified-code-is-not-loaded
def test_an_analyte_left_out_is_not_loaded_and_is_named_with_its_reason(
    db: None, seed: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(seed, unit(), analyte())
    row = Biomarker.objects.get()
    assert (row.loinc_code, row.name) == ("9999-1", "Reviewed Marker B")
    assert row.long_name == "INVENTED long name of Marker B"
    assert (row.unit.ucum_code, row.source.name) == ("mg/L", SOURCE["name"])
    assert row.role == "baseline"
    # Marker B counts by its tie: its stored name differs and no LOINC release is there.
    assert not LoincTerm.objects.exists()
    found = without_code(capsys.readouterr().out)
    assert found == "2 (Marker C: two codes fit; Marker D: nobody looked)"


# scenario: terminology-reference-data::an-indicator-without-a-verified-code-is-not-loaded
@pytest.mark.parametrize("tie", ["Marker C", "Marker E", "marker b"])
def test_a_tie_to_an_analyte_left_out_or_unknown_is_refused(
    db: None, seed: Path, tie: str
) -> None:
    with pytest.raises(CommandError, match=f"a.json row 1: analyte '{tie}' is not in"):
        run(seed, unit(), analyte(tie))
    assert not Biomarker.objects.exists() and not Unit.objects.exists()


# scenario: terminology-reference-data::an-indicator-without-a-verified-code-is-not-loaded
@pytest.mark.parametrize("status", ["DEPRECATED", "DISCOURAGED", "TRIAL", None])
def test_a_code_not_active_in_the_imported_release_is_refused(
    db: None, seed: Path, status: str | None
) -> None:
    source = Source.objects.create(**{**SOURCE, "name": "INVENTED RELEASE"})
    LoincTerm.objects.create(loinc_num="9999-7", status="ACTIVE", source=source)
    if status:
        LoincTerm.objects.create(loinc_num="9999-1", status=status, source=source)
    with pytest.raises(CommandError, match=r"Marker B \(9999-1\) is not ACTIVE"):
        run(seed, unit(), analyte())
    assert not Biomarker.objects.exists()
    run(seed, unit(), analyte(code="9999-7"))
    assert Biomarker.objects.get().loinc_code == "9999-7"


@pytest.mark.parametrize(
    ("second", "message"),
    [
        (analyte(code="9999-2"), "analyte 'Marker B' has a code already"),
        (analyte("Marker D"), "code '9999-1' has an analyte already"),
    ],
)
@pytest.mark.parametrize("same_file", [True, False])
def test_one_analyte_has_one_code(
    db: None, seed: Path, second: Row, message: str, same_file: bool
) -> None:
    rows = [unit(), analyte()]
    if same_file:
        rows.append(second)
    else:
        (seed / "b.json").write_text(json.dumps({"rows": [second]}))
    with pytest.raises(CommandError, match=message):
        run(seed, *rows)
    assert Biomarker.objects.count() == (0 if same_file else 1)


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (analyte(name=" "), "fields.name must be a non-blank string"),
        (analyte(long_name=None), "fields.long_name must be a non-blank string"),
        (analyte(code="9" * 21), "fields.loinc_code is longer than 20"),
        (analyte(role="safety"), "unknown or missing fields: role"),
        (analyte(unit="ghost"), "analyte unit 'ghost' does not exist"),
        (analyte(unit=None), "analyte unit None does not exist"),
        ({**analyte(), "source": None}, "missing source"),
    ],
)
def test_a_malformed_row_is_refused(
    db: None, seed: Path, row: Row, message: str
) -> None:
    with pytest.raises(CommandError, match=f"a.json row 1: {message}"):
        run(seed, unit(), row)
    assert not Biomarker.objects.exists()


def results() -> list[tuple[Any, ...]]:
    rows = LabResult.objects.order_by("biomarker__loinc_code", "collected_at", "pk")
    return list(
        rows.values_list(
            "biomarker_id",
            "biomarker__loinc_code",
            "reported_value",
            "reported_unit",
            "normalised_value",
        )
    )


def test_the_rows_of_the_demo_are_taken_over_with_their_results(
    db: None, seed: Path, tmp_path: Path
) -> None:
    assert seed_loader.DEMO_SOURCE == SYNTHETIC_SOURCE
    (tmp_path / "personas").mkdir()
    path = write_personas(tmp_path / "personas", dataset())
    call_command("load_demo", personas=str(path))
    before, other = results(), Biomarker.objects.filter(loinc_code="9999-2").values()
    untouched = list(other)
    assert len(before) == 3

    run(seed, unit(), analyte())
    row = Biomarker.objects.get(loinc_code="9999-1")
    assert (row.name, row.source.name) == ("Reviewed Marker B", SOURCE["name"])
    assert (row.unit.display, row.unit.source) == ("reviewed mg/L", row.source)
    assert results() == before
    assert list(other.all()) == untouched

    after = stored()
    units = list(Unit.objects.order_by("pk").values())
    call_command("load_demo", personas=str(path))
    run(seed, unit(), analyte())
    assert stored() == after
    assert list(Unit.objects.order_by("pk").values()) == units
    assert results() == before


def test_the_demo_leaves_the_rows_that_were_there_first(
    db: None, seed: Path, tmp_path: Path
) -> None:
    run(seed, unit(), analyte())
    reviewed = stored()
    (tmp_path / "personas").mkdir()
    path = write_personas(tmp_path / "personas", dataset())
    call_command("load_demo", personas=str(path))
    assert stored()[:1] == reviewed
    assert LabResult.objects.filter(biomarker_id=reviewed[0]["id"]).exists()


def stored_by(name: str, unit_code: str) -> Biomarker:
    source = Source.objects.create(**{**SOURCE, "name": name})
    row = Unit.objects.create(ucum_code=unit_code, display="old", source=source)
    return Biomarker.objects.create(
        loinc_code="9999-1", name="Old name", role="safety", unit=row, source=source
    )


@pytest.mark.parametrize(
    ("source", "unit_code", "message"),
    [
        (SYNTHETIC_SOURCE, "g/L", r"Marker B \(9999-1\) is stored in g/L, not in mg/L"),
        ("ANOTHER SOURCE", "mg/L", "already stored from another source, ANOTHER"),
    ],
)
def test_a_stored_analyte_of_another_unit_or_source_is_never_changed(
    db: None, seed: Path, source: str, unit_code: str, message: str
) -> None:
    stored_by(source, unit_code)
    before = stored()
    with pytest.raises(CommandError, match=message):
        run(seed, unit(), analyte())
    assert stored() == before


def test_a_takeover_keeps_the_role(db: None, seed: Path) -> None:
    old = stored_by(SYNTHETIC_SOURCE, "mg/L")
    run(seed, unit(), analyte())
    row = Biomarker.objects.get()
    assert (row.pk, row.role, row.name) == (old.pk, "safety", "Reviewed Marker B")


# --- the reasons -------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("analytes", "message"),
    [
        ([{"name": "Marker E", "reason": "x"}], "'Marker E' is not in the first set"),
        ([{"name": "Marker C", "reason": " "}], "reason must be a non-blank string"),
        ([{"name": "Marker C", "reason": "x"}] * 2, "'Marker C' is there twice"),
    ],
)
def test_a_malformed_file_of_reasons_stops_before_any_row(
    db: None,
    seed: Path,
    tmp_path: Path,
    analytes: list[Row],
    message: str,
) -> None:
    content = {"source": "x", "otherwise": "y", "analytes": analytes}
    (tmp_path / "data" / "left_out_file.json").write_text(json.dumps(content))
    with pytest.raises(CommandError, match=message):
        run(seed, unit(), analyte())
    assert not Unit.objects.exists()


# --- the committed files ------------------------------------------------------ #


def committed_rows(model: str) -> list[Row]:
    rows = [
        row
        for path in sorted(seed_loader.SEED_DIR.glob("*.json"))
        for row in json.loads(path.read_text(encoding="utf-8"))["rows"]
    ]
    return [row for row in rows if row["model"] == model]


@pytest.fixture
def committed_lists(invented_files: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """The real first set and reasons, in place of the invented ones."""
    monkeypatch.setattr("terminology.first_set.FIRST_SET_FILE", FIRST_SET_FILE)
    monkeypatch.setattr("terminology.first_set.LEFT_OUT_FILE", LEFT_OUT_FILE)


# scenario: terminology-reference-data::an-indicator-without-a-verified-code-is-not-loaded
@pytest.mark.parametrize("batch", [FIRST_BATCH, SECOND_BATCH])
def test_each_analyte_of_a_batch_is_loaded_or_left_out_with_a_reason(
    batch: set[str],
) -> None:
    reasons = set(read_left_out(LEFT_OUT_FILE, read_first_set(FIRST_SET_FILE)).reasons)
    ties = {row["fields"]["analyte"] for row in committed_rows("biomarker")}
    assert ties & batch and reasons & batch
    assert batch <= ties | reasons
    assert not ties & reasons


# scenario: terminology-reference-data::an-indicator-without-a-verified-code-is-not-loaded
def test_the_report_gives_a_reason_for_each_analyte_without_a_code(
    db: None, committed_lists: None, capsys: pytest.CaptureFixture[str]
) -> None:
    wanted = read_first_set(FIRST_SET_FILE)
    left_out = read_left_out(LEFT_OUT_FILE, wanted)
    ties = {row["fields"]["analyte"] for row in committed_rows("biomarker")}
    assert set(wanted.analytes) == FIRST_BATCH | SECOND_BATCH | NOT_EXAMINED
    assert set(wanted.analytes) - ties - set(left_out.reasons) == NOT_EXAMINED

    call_command("seed_reference")
    missing = [name for name in wanted.analytes if name not in ties]
    named = "; ".join(f"{name}: {left_out.reason(name)}" for name in missing)
    found = without_code(capsys.readouterr().out)
    assert found == f"{len(missing)} ({named})"
    assert found.count("not examined yet") == len(NOT_EXAMINED)


def test_the_committed_rows_have_a_code_a_unit_and_their_notice() -> None:
    units = {row["fields"]["ucum_code"] for row in committed_rows("unit")}
    for row in committed_rows("biomarker"):
        assert re.fullmatch(r"\d{1,5}-\d", row["fields"]["loinc_code"])
        assert row["fields"]["unit"] in units
        # The release that was read. Its importer uses the name "LOINC" with its own
        # day, so the same name here would make one of the two refuse the other.
        assert row["source"]["version"] == "2.83"
        assert row["source"]["name"] != "LOINC"
    for path in seed_loader.SEED_DIR.glob("*.json"):
        text = path.read_text(encoding="utf-8")
        if '"biomarker"' in text:
            assert "This material contains content from LOINC" in text


def reference_rows() -> tuple[list[Row], ...]:
    units, sources = Unit.objects.order_by("pk"), Source.objects.order_by("pk")
    return stored(), list(units.values()), list(sources.values())


def test_the_committed_files_load_twice_with_the_same_rows(
    db: None, committed_lists: None
) -> None:
    call_command("seed_reference")
    first = reference_rows()
    assert len(first[0]) == len(committed_rows("biomarker"))
    call_command("seed_reference")
    assert reference_rows() == first


def test_the_committed_files_load_twice_over_the_demo_personas(
    db: None, committed_lists: None
) -> None:
    call_command("load_demo", personas=str(DEMO_DATASET), verbosity=0)
    before = results()
    codes = {row["loinc_code"] for row in stored()}
    assert before

    call_command("seed_reference")
    first = reference_rows()
    committed = {row["fields"]["loinc_code"] for row in committed_rows("biomarker")}
    assert {row["loinc_code"] for row in first[0]} == codes | committed
    assert results() == before
    call_command("seed_reference")
    assert reference_rows() == first
    assert results() == before

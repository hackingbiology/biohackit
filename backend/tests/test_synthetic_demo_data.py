# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Invented demo data (x05 b3c1): the rules of the dataset check, the provenance model,
load_demo and the distributions builder. Codes such as 9999-1 are fixtures."""

import json
import subprocess
import sys
from collections.abc import Callable
from copy import deepcopy
from datetime import date
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabReport, LabResult
from demo.distributions import build_distributions
from demo.load import LoadError, _validate_provenance
from demo.models import DemoProvenance
from demo.personas import build_personas
from protocols.models import Protocol
from substances.models import Substance
from terminology.models import (
    LoincTerm,
    OptimalRange,
    ReferenceRange,
    SafetyThreshold,
    Source,
    Unit,
    UnitConversion,
)

CHECK = Path(django_settings.BASE_DIR).parent / "tools" / "demo" / "check_dataset.py"
NOTE = "synthetic demo data, invented: not a measurement of any person"
SYNTHETIC = {"kind": "synthetic", "note": NOTE}
SAMPLED = {"kind": "sampled", "note": "sampled from distribution 9999-1/mg/L"}
POST = {
    "kind": "post",
    "pseudonym": "poster-one",
    "site": "forum.example.org",
    "post_url": "https://forum.example.org/t/1",
    "post_date": "2024-01-05",
    "snapshot_hash": "ab" * 32,
}
Data = dict[str, Any]


def dataset() -> Data:
    def points(*values: str) -> list[Data]:
        return [
            {"date": f"2026-0{i}-05", "value": v, "provenance": dict(SYNTHETIC)}
            for i, v in enumerate(values, 1)
        ]

    return {
        "synthetic": True,
        "analytes": {"9999-1": "First thing", "9999-2": "Second thing"},
        "personas": [
            {
                "id": "self-tracker",
                "title": "Self-tracker",
                "labs": [
                    {"loinc_code": "9999-1", "ucum": "mg/L", "points": points("1.20")},
                    {"loinc_code": "9999-2", "ucum": "%", "points": points("5", "6")},
                ],
                "therapies": [],
            }
        ],
    }


def write(tmp_path: Path, data: Data) -> Path:
    folder = tmp_path / "data"
    folder.mkdir(exist_ok=True)
    path = folder / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def check(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECK), str(path.parent)],
        capture_output=True,
        text=True,
        check=False,
    )


def run(path: Path) -> str:
    out = StringIO()
    call_command("load_demo", personas=str(path), stdout=out)
    return out.getvalue()


def first_point(data: Data) -> Data:
    point: Data = data["personas"][0]["labs"][0]["points"][0]
    return point


@pytest.fixture(autouse=True)
def password(settings) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"


# --- dataset check ---------------------------------------------------------------


def test_synthetic_file_passes_the_check(tmp_path):
    result = check(write(tmp_path, dataset()))
    assert result.returncode == 0, result.stdout


# scenario: product-walkthrough::synthetic-record-with-attribution-refused
@pytest.mark.parametrize(
    "key",
    ["pseudonym", "site", "post_url", "post_date", "snapshot_hash", "citation"],
)
def test_synthetic_value_with_attribution_refused(db, tmp_path, key):
    data = dataset()
    first_point(data)["provenance"][key] = "x"
    path = write(tmp_path, data)
    result = check(path)
    assert result.returncode == 1
    assert f"{path}: a synthetic persona value carries {key}" in result.stdout
    with pytest.raises(CommandError, match="fails the dataset check"):
        run(path)
    assert not User.objects.exists()


# scenario: product-walkthrough::synthetic-record-with-attribution-refused
@pytest.mark.parametrize(
    "note", [None, "", "invented", NOTE + ", see https://example.org/paper"]
)
def test_synthetic_value_needs_exactly_the_fixed_note(tmp_path, note):
    data = dataset()
    first_point(data)["provenance"]["note"] = note
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert "lacks the note" in result.stdout


# scenario: product-walkthrough::synthetic-and-extracted-values-not-mixed
@pytest.mark.parametrize("other", [POST, SAMPLED])
@pytest.mark.parametrize("marked", [True, False])
def test_mixed_file_refused(tmp_path, other, marked):
    data = dataset()
    first_point(data)["provenance"] = other
    if not marked:
        del data["synthetic"]
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    expected = "holds a value of another origin" if marked else "not marked synthetic"
    assert expected in result.stdout


# scenario: product-walkthrough::synthetic-and-extracted-values-not-mixed
def test_mixed_therapy_refused(tmp_path):
    data = dataset()
    data["personas"][0]["therapies"] = [{"dose": "1", "provenance": SAMPLED}]
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert "holds a value of another origin" in result.stdout


def _set(key: str, value: object) -> Callable[[Data], None]:
    return lambda data: data.update({key: value})


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.pop("synthetic"), "not marked synthetic"),
        (_set("synthetic", "yes"), "marker must be true"),
        (_set("synthetic", False), "marker must be true"),
        (_set("corpus", {"posts": 1}), "unknown key: corpus"),
        (_set("analytes", ["9999-1"]), "lacks an analytes object"),
        (_set("analytes", {"9999-1": "First thing"}), "no name for 9999-2"),
        (_set("analytes", {"9999-1": " ", "9999-2": "B"}), "no name for 9999-1"),
        (
            lambda d: d["personas"].append(
                {
                    **deepcopy(d["personas"][0]),
                    "labs": [{**d["personas"][0]["labs"][0], "ucum": "g/L"}],
                }
            ),
            "9999-1 is used with several units",
        ),
        (lambda d: d["personas"].append("x"), "a persona is not an object"),
        (lambda d: d["personas"][0].update(labs={"a": 1}), "must be lists"),
    ],
)
def test_malformed_synthetic_file_refused(tmp_path, change, message):
    data = dataset()
    change(data)
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert message in result.stdout
    assert "Traceback" not in result.stderr


# --- provenance model ------------------------------------------------------------


def test_loader_refuses_attribution_on_a_synthetic_value():
    _validate_provenance(SYNTHETIC, "x")
    with pytest.raises(LoadError, match="names no post or source"):
        _validate_provenance({**SYNTHETIC, "citation": "x"}, "x")
    with pytest.raises(LoadError, match="must be post, sampled or synthetic"):
        _validate_provenance({"kind": "other"}, "x")


# scenario: product-walkthrough::synthetic-record-with-attribution-refused
@pytest.mark.parametrize(
    "extra",
    [
        {"note": ""},
        {"pseudonym": "p"},
        {"site": "s"},
        {"post_url": "https://example.org/1"},
        {"post_date": date(2026, 1, 5)},
        {"snapshot_hash": "ab"},
    ],
)
def test_database_refuses_a_synthetic_row_with_attribution(db, tmp_path, extra):
    run(write(tmp_path, dataset()))
    row = DemoProvenance.objects.first()
    assert row is not None
    with pytest.raises(IntegrityError), transaction.atomic():
        DemoProvenance.objects.filter(pk=row.pk).update(**extra)


# --- load_demo -------------------------------------------------------------------


# scenario: product-walkthrough::synthetic-personas-loaded-and-marked
def test_synthetic_values_loaded_and_marked(db, tmp_path):
    out = run(write(tmp_path, dataset()))
    assert "created 2 units, 2 biomarkers (synthetic demo data)" in out
    assert "skipped" not in out
    assert User.objects.get().is_demo
    assert LabResult.objects.count() == 3
    for result in LabResult.objects.all():
        assert result.demo_provenance.kind == "synthetic"
        assert result.demo_provenance.note == NOTE
        # Never counted in an aggregation: no laboratory, no method.
        assert not result.aggregation_eligible


# scenario: product-walkthrough::synthetic-catalogue-rows-created-in-demo-database-only
def test_catalogue_rows_created_without_reference_data(db, tmp_path):
    before = [
        m.objects.count()
        for m in (
            ReferenceRange,
            OptimalRange,
            SafetyThreshold,
            UnitConversion,
            LoincTerm,
        )
    ]
    run(write(tmp_path, dataset()))
    source = Source.objects.get(name="Synthetic demo data")
    marker = Biomarker.objects.get(loinc_code="9999-1")
    assert (marker.name, marker.unit.ucum_code) == ("First thing", "mg/L")
    assert (marker.source, marker.unit.source) == (source, source)
    assert (marker.role, marker.category, marker.long_name) == ("baseline", None, "")
    assert before == [
        m.objects.count()
        for m in (
            ReferenceRange,
            OptimalRange,
            SafetyThreshold,
            UnitConversion,
            LoincTerm,
        )
    ]


# scenario: product-walkthrough::synthetic-catalogue-rows-created-in-demo-database-only
def test_existing_catalogue_rows_never_overwritten(db, tmp_path):
    own = Source.objects.create(
        name="fixture",
        licence="test only",
        url="https://example.org/fixture",
        retrieved_at=date(2026, 12, 1),
    )
    unit = Unit.objects.create(ucum_code="mg/L", display="own display", source=own)
    marker = Biomarker.objects.create(
        loinc_code="9999-1",
        name="Own name",
        role=BiomarkerRole.SAFETY,
        unit=unit,
        source=own,
    )
    assert "created 1 units, 1 biomarkers" in run(write(tmp_path, dataset()))
    unit.refresh_from_db()
    marker.refresh_from_db()
    assert (unit.display, unit.source) == ("own display", own)
    assert (marker.name, marker.role, marker.source) == ("Own name", "safety", own)


# scenario: product-walkthrough::synthetic-catalogue-rows-created-in-demo-database-only
# scenario: product-walkthrough::load-demo-refused-on-real-database
def test_real_database_gets_no_row(db, tmp_path):
    User.objects.create_user(email="real@example.com", password="x-y-z-12345")
    models = (Unit, Biomarker, Source, User, LabReport, DemoProvenance)
    before = [m.objects.count() for m in models]
    with pytest.raises(CommandError, match="not a demo user"):
        run(write(tmp_path, dataset()))
    assert [m.objects.count() for m in models] == before


def test_unset_password_creates_no_catalogue(db, tmp_path, settings):
    settings.BIOHACKIT_DEMO_PASSWORD = ""
    before = Source.objects.count()
    assert "unset, skipping" in run(write(tmp_path, dataset()))
    assert Source.objects.count() == before
    assert not Biomarker.objects.filter(loinc_code="9999-1").exists()


# scenario: product-walkthrough::synthetic-catalogue-rows-created-in-demo-database-only
def test_sampled_file_creates_no_catalogue(db, tmp_path):
    data = dataset()
    del data["synthetic"], data["analytes"]
    for lab in data["personas"][0]["labs"]:
        for point in lab["points"]:
            point["provenance"] = SAMPLED
    biomarkers, units = Biomarker.objects.count(), Unit.objects.count()
    assert "skipped 2 series (no-biomarker)" in run(write(tmp_path, data))
    assert (Biomarker.objects.count(), Unit.objects.count()) == (biomarkers, units)


# scenario: product-walkthrough::synthetic-personas-loaded-and-marked
def test_synthetic_therapy_loaded_with_its_unit(db, tmp_path):
    Substance.objects.create(name="synthetic-drug-x")
    data = dataset()
    data["personas"][0]["therapies"] = [
        {
            "substance_name": "synthetic-drug-x",
            "substance_codes": [],
            "ucum": "mg",
            "timing": {"frequency": 1, "period": 1, "periodUnit": "d"},
            "dose": "1",
            "date": "2026-01-05",
            "provenance": SYNTHETIC,
        }
    ]
    assert "1 protocols, 1 therapies" in run(write(tmp_path, data))
    row = Protocol.objects.get().demo_provenance.get()
    assert (row.kind, row.note) == ("synthetic", NOTE)


# --- a downloaded file says that its values are invented ------------------------------


def download(report: LabReport, kind: str) -> Data:
    client = APIClient()
    client.force_authenticate(report.owner)
    response = client.get(f"/api/labs/reports/{report.pk}/{kind}/")
    assert response.status_code == 200
    body: Data = json.loads(response.content)
    return body


def observations(bundle: Data) -> list[Data]:
    resources = [entry["resource"] for entry in bundle["entry"]]
    return [r for r in resources if r["resourceType"] == "Observation"]


# scenario: product-walkthrough::synthetic-lab-report-export-marked
def test_fhir_export_marks_each_synthetic_value(db, tmp_path):
    run(write(tmp_path, dataset()))
    report = LabReport.objects.order_by("pk").first()
    assert report is not None
    found = observations(download(report, "fhir"))
    assert [o["note"] for o in found] == [[{"text": NOTE}]] * 2


# scenario: product-walkthrough::synthetic-lab-report-export-marked
def test_omop_export_marks_a_synthetic_report(db, tmp_path):
    run(write(tmp_path, dataset()))
    report = LabReport.objects.order_by("pk").first()
    assert report is not None
    body = download(report, "omop")
    assert (body["synthetic"], body["note"]) == (True, NOTE)
    assert len(body["rows"]) == 2


# scenario: product-walkthrough::synthetic-lab-report-export-marked
@pytest.mark.parametrize("origin", ["sampled", None])
def test_exports_of_other_values_carry_no_mark(db, tmp_path, origin):
    run(write(tmp_path, dataset()))
    if origin is None:
        DemoProvenance.objects.all().delete()
    else:
        DemoProvenance.objects.update(kind=origin)
    report = LabReport.objects.order_by("pk").first()
    assert report is not None
    assert all("note" not in o for o in observations(download(report, "fhir")))
    assert set(download(report, "omop")) == {"omop_cdm_version", "columns", "rows"}


# --- never a source for statistics -------------------------------------------------


# scenario: product-walkthrough::synthetic-values-excluded-from-distributions
@pytest.mark.parametrize(
    "mark", [{"provenance": SYNTHETIC}, {"kind": "synthetic"}, {"synthetic": True}]
)
def test_distributions_refuse_synthetic_records(mark):
    lab = {**POST, "loinc_code": "9999-1", "ucum": "mg/L", "value": "1"}
    therapy = {
        **POST,
        "substance_name": "S",
        "substance_codes": [],
        "ucum": "mg",
        "dose": "1",
        "timing": {"frequency": 1, "period": 1, "periodUnit": "d"},
    }
    assert build_distributions([lab], [therapy], {})["analytes"]
    for labs, therapies in (([lab, {**lab, **mark}], []), ([], [{**therapy, **mark}])):
        with pytest.raises(ValueError, match="synthetic record"):
            build_distributions(labs, therapies, {})
        with pytest.raises(ValueError, match="synthetic record"):
            build_personas(labs, therapies, {}, frozenset(), 0)


# scenario: product-walkthrough::synthetic-values-excluded-from-distributions
def test_build_personas_command_names_the_problem(tmp_path):
    files = {"records": [{"kind": "synthetic"}], "therapies": [], "distributions": {}}
    options = {}
    for name, content in files.items():
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        options[name] = str(path)
    out = tmp_path / "personas.json"
    with pytest.raises(CommandError, match="synthetic record"):
        call_command("build_personas", out=str(out), **options)
    assert not out.exists()

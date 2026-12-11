# SPDX-License-Identifier: AGPL-3.0-or-later
"""load_demo (x05 a4b1): hand-written personas fixture, no crawl data, no network."""

import json
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabReport, LabResult
from demo.models import DemoProvenance
from terminology.models import Source, Unit

HASH = "ab" * 32
POST = {
    "kind": "post",
    "pseudonym": "poster-one",
    "site": "forum.example.org",
    "post_url": "https://forum.example.org/t/1",
    "post_date": "2024-01-05",
    "snapshot_hash": HASH,
}
SAMPLED = {"kind": "sampled", "note": "sampled from distribution 9999-1/mg/L"}


def persona(pid: str, labs: list) -> dict:
    return {"id": pid, "title": pid.title(), "labs": labs, "therapies": []}


def series(code: str, unit: str, points: list) -> dict:
    return {"loinc_code": code, "ucum": unit, "points": points}


def point(day: str, value: str, prov: dict) -> dict:
    return {"date": day, "value": value, "provenance": prov}


@pytest.fixture
def catalogue(db):
    source = Source.objects.create(
        name="fixture",
        licence="test only",
        url="https://example.org/fixture",
        retrieved_at=date(2026, 12, 1),
    )
    unit = Unit.objects.create(ucum_code="mg/L", display="mg/L", source=source)
    Biomarker.objects.create(
        name="Fixture analyte",
        loinc_code="9999-1",
        role=BiomarkerRole.SAFETY,
        unit=unit,
        source=source,
    )
    return unit


@pytest.fixture
def personas_file(tmp_path: Path) -> Path:
    data = {
        "personas": [
            persona(
                "self-tracker",
                [
                    series(
                        "9999-1",
                        "mg/L",
                        [
                            point("2024-01-05", "1.20", POST),
                            point("2024-02-01", "3.1415", SAMPLED),
                        ],
                    ),
                    series("0000-0", "mg/L", [point("2024-01-05", "5", SAMPLED)]),
                    series("9999-1", "zz/zz", [point("2024-01-05", "5", SAMPLED)]),
                ],
            ),
            persona("clinician-guided-protocol", []),
            persona(
                "n-of-1-researcher",
                [series("9999-1", "mg/L", [point("2024-01-05", "7", SAMPLED)])],
            ),
        ]
    }
    data["personas"][1]["therapies"] = [
        {
            "substance_name": "x",
            "substance_codes": {},
            "ucum": "mg",
            "timing": {},
            "dose": "1",
            "date": "2024-01-05",
            "provenance": POST,
        }
    ]
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def password(settings):
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"


def run(path: Path) -> str:
    out = StringIO()
    call_command("load_demo", personas=str(path), stdout=out)
    return out.getvalue()


def snapshot() -> list[tuple]:
    return sorted(
        (
            r.report.owner.username,
            r.biomarker.loinc_code,
            r.reported_value,
            r.reported_unit,
            r.demo_provenance.kind,
        )
        for r in LabResult.objects.select_related("report__owner", "biomarker")
    )


# scenario: product-walkthrough::demo-personas-loaded-with-provenance
def test_personas_loaded_with_provenance(catalogue, personas_file):
    run(personas_file)
    users = User.objects.order_by("username")
    assert [u.username for u in users] == [
        "clinician-guided-protocol",
        "n-of-1-researcher",
        "self-tracker",
    ]
    assert all(u.is_demo and u.check_password("demo-pass-phrase-9") for u in users)
    assert LabResult.objects.count() == 3
    assert DemoProvenance.objects.count() == LabResult.objects.count()
    for result in LabResult.objects.all():
        assert result.demo_provenance.result_id == result.pk
    post = DemoProvenance.objects.get(kind="post")
    assert (post.pseudonym, post.site, post.post_url) == (
        "poster-one",
        "forum.example.org",
        "https://forum.example.org/t/1",
    )
    assert post.post_date == date(2024, 1, 5)
    assert post.snapshot_hash == HASH
    assert post.result.reported_value == Decimal("1.2")
    sampled = DemoProvenance.objects.get(result__reported_value=Decimal("3.1415"))
    assert sampled.kind == "sampled"
    assert sampled.note.startswith("sampled from distribution")
    assert LabReport.objects.filter(owner__username="self-tracker").count() == 2
    assert LabResult.objects.get(reported_value=Decimal("7")).reported_unit == "mg/L"


# scenario: product-walkthrough::load-demo-refused-on-real-database
def test_refused_on_real_database(catalogue, personas_file):
    User.objects.create_user(email="real@example.com", password="x-y-z-12345")
    with pytest.raises(CommandError, match="not a demo user"):
        run(personas_file)
    assert User.objects.count() == 1
    assert LabResult.objects.count() == 0
    assert DemoProvenance.objects.count() == 0


def test_refused_when_dataset_check_fails(catalogue, tmp_path):
    bad = tmp_path / "personas.json"
    bad.write_text(json.dumps({"personas": [{"id": "x"}]}), encoding="utf-8")
    with pytest.raises(CommandError, match="fails the dataset check"):
        run(bad)
    assert User.objects.count() == 0


def test_unset_password_skips(catalogue, personas_file, settings):
    settings.BIOHACKIT_DEMO_PASSWORD = ""
    assert "unset, skipping" in run(personas_file)
    assert User.objects.count() == 0


# scenario: product-walkthrough::load-demo-reload-idempotent
def test_reload_is_idempotent(catalogue, personas_file):
    run(personas_file)
    first = snapshot()
    counts = (
        User.objects.count(),
        LabReport.objects.count(),
        LabResult.objects.count(),
    )
    run(personas_file)
    assert snapshot() == first
    assert counts == (
        User.objects.count(),
        LabReport.objects.count(),
        LabResult.objects.count(),
    )
    assert DemoProvenance.objects.count() == counts[2]


# scenario: product-walkthrough::unmapped-demo-series-skipped
def test_unmapped_series_skipped(catalogue, personas_file):
    biomarkers = Biomarker.objects.count()
    out = run(personas_file)
    assert "skipped 1 series (no-biomarker)" in out
    assert "skipped 1 series (no-unit)" in out
    assert Biomarker.objects.count() == biomarkers
    assert not LabResult.objects.filter(biomarker__loinc_code="0000-0").exists()
    assert LabResult.objects.count() == 3


def _mutated(tmp_path: Path, mutate) -> Path:
    data = {
        "personas": [
            persona(
                "self-tracker",
                [series("9999-1", "mg/L", [point("2024-01-05", "1", dict(POST))])],
            )
        ]
    }
    mutate(data["personas"][0]["labs"][0]["points"][0])
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_numeric_value_refused(catalogue, tmp_path):
    path = _mutated(tmp_path, lambda p: p.update(value=1.2))
    with pytest.raises(CommandError, match="decimal strings"):
        run(path)
    assert not LabResult.objects.exists()


def test_post_without_pseudonym_refused(catalogue, tmp_path):
    path = _mutated(tmp_path, lambda p: p["provenance"].pop("pseudonym"))
    with pytest.raises(CommandError, match="pseudonym"):
        run(path)


def test_seven_decimals_refused(catalogue, tmp_path):
    path = _mutated(tmp_path, lambda p: p.update(value="1.1234567"))
    with pytest.raises(CommandError, match="cannot be stored"):
        run(path)
    assert not LabResult.objects.exists()


def test_non_http_post_url_refused(catalogue, tmp_path):
    path = _mutated(
        tmp_path, lambda p: p["provenance"].update(post_url="javascript:alert(1)")
    )
    with pytest.raises(CommandError, match="http"):
        run(path)
    assert not LabResult.objects.exists()


def test_repeated_persona_id_refused(catalogue, tmp_path):
    labs = [series("9999-1", "mg/L", [point("2024-01-05", "1", SAMPLED)])]
    data = {"personas": [persona("self-tracker", labs), persona("self-tracker", labs)]}
    path = tmp_path / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(CommandError, match="unique"):
        run(path)
    assert User.objects.count() == 0

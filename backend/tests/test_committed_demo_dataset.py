# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The committed demo dataset (x05 b3a): data/demo/personas.json, when present.

The file is written only by extract_demo and build_personas (docs/DEMO-DATA.md).
The same checks run on a file built here from hand-written fixture records, so
they are exercised while no dataset is committed (Q1395, Q1396).
"""

import json
from datetime import date
from pathlib import Path

import pytest
from django.conf import settings as django_settings

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabResult
from demo.distributions import build_distributions
from demo.extract import dumps
from demo.load import (
    LoadError,
    Persona,
    dataset_problems,
    load_personas,
    read_personas,
)
from demo.models import DemoProvenance
from demo.personas import PERSONAS, build_personas
from terminology.models import Source, Unit

DEMO_DIR = Path(django_settings.BASE_DIR).parent / "data" / "demo"
DATASET = DEMO_DIR / "personas.json"
CORPUS = {"first_post_date": "2024-01-01", "last_post_date": "2024-03-01"}
NO_REMOVALS: frozenset[str] = frozenset()


@pytest.fixture(autouse=True)
def password(settings) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"


def fixture_record(value: str, who: str, day: str) -> dict[str, str]:
    return {
        "site": "forum.example.org",
        "loinc_code": "9999-1",
        "value": value,
        "ucum": "mg/L",
        "pseudonym": who,
        "post_url": f"https://forum.example.org/t/1/{who}-{day}",
        "post_date": day,
        "snapshot_hash": "ab" * 32,
    }


FIXTURE_THERAPY: dict[str, object] = {
    "site": "forum.example.org",
    "substance_name": "Fixture substance",
    "substance_codes": [],
    "dose": "5",
    "ucum": "mg",
    "timing": {"frequency": 1, "period": 1, "periodUnit": "d"},
    "pseudonym": "poster-one",
    "post_url": "https://forum.example.org/t/1/2",
    "post_date": "2024-01-05",
    "snapshot_hash": "cd" * 32,
}


def built(tmp_path: Path, records: list[dict[str, str]]) -> Path:
    """A personas.json written the way `manage.py build_personas --seed 0` writes it."""
    therapies = [FIXTURE_THERAPY] if records else []
    distributions = build_distributions(records, therapies, CORPUS)
    data = build_personas(records, therapies, distributions, NO_REMOVALS, 0)
    path = tmp_path / "personas.json"
    path.write_text(dumps(data), encoding="utf-8")
    return path


def matching_catalogue(personas: list[Persona]) -> None:
    """Test-only Biomarker/Unit rows for the series of the file (not reference data)."""
    source = Source.objects.create(
        name="fixture",
        licence="test only",
        url="https://example.org/fixture",
        retrieved_at=date(2026, 12, 1),
    )
    for lab in (lab for persona in personas for lab in persona["labs"]):
        unit, _ = Unit.objects.get_or_create(
            ucum_code=lab["ucum"], defaults={"display": lab["ucum"], "source": source}
        )
        Biomarker.objects.get_or_create(
            loinc_code=lab["loinc_code"],
            defaults={
                "name": lab["loinc_code"],
                "role": BiomarkerRole.SAFETY,
                "unit": unit,
                "source": source,
            },
        )


def assert_passes_check_and_loads(path: Path) -> None:
    assert dataset_problems(path) == []
    personas = read_personas(path)
    assert [p["id"] for p in personas] == [role for role, _, _ in PERSONAS]
    points = sum(len(lab["points"]) for p in personas for lab in p["labs"])
    assert points > 0, "a dataset without a lab series must not be committed"
    matching_catalogue(personas)
    summary = load_personas(path)
    assert summary.users == 3
    assert not summary.skipped
    users = User.objects.order_by("username")
    assert sorted(p["id"] for p in personas) == [u.username for u in users]
    assert all(u.is_demo for u in users)
    assert LabResult.objects.count() == points
    assert DemoProvenance.objects.count() == points


# scenario: product-walkthrough::committed-demo-dataset-passes-check-and-loads
def test_committed_dataset_passes_check_and_loads(db):
    if not DATASET.is_file():
        pytest.skip("no demo dataset is committed: the pipeline gave no lab series")
    assert_passes_check_and_loads(DATASET)


def test_demo_directory_holds_only_the_dataset():
    found = sorted(p.name for p in DEMO_DIR.rglob("*") if p.is_file())
    assert found in ([], ["personas.json"])


def test_the_same_checks_pass_on_a_file_built_from_fixture_records(db, tmp_path):
    records = [
        fixture_record("10", "poster-one", "2024-01-05"),
        fixture_record("30", "poster-one", "2024-02-05"),
    ]
    path = built(tmp_path, records)
    # build_personas writes integers (seed, FHIR timing); load_demo must read them.
    top = json.loads(path.read_text(encoding="utf-8"))
    assert top["seed"] == 0
    assert top["personas"][0]["therapies"][0]["timing"]["frequency"] == 1
    assert_passes_check_and_loads(path)


def test_integer_lab_value_is_refused(db, tmp_path):
    path = built(tmp_path, [fixture_record("10", "poster-one", "2024-01-05")])
    top = json.loads(path.read_text(encoding="utf-8"))
    top["personas"][0]["labs"][0]["points"][0]["value"] = 10
    path.write_text(json.dumps(top), encoding="utf-8")
    with pytest.raises(LoadError, match="lacks a text value for 'value'"):
        load_personas(path)
    assert not User.objects.exists()


# scenario: product-walkthrough::empty-pipeline-output-is-not-a-dataset
def test_empty_pipeline_output_fails_check_and_is_not_loaded(db, tmp_path):
    path = built(tmp_path, [])
    assert dataset_problems(path) == ["a persona holds no value with provenance"]
    with pytest.raises(LoadError, match="fails the dataset check"):
        load_personas(path)
    assert not User.objects.exists()

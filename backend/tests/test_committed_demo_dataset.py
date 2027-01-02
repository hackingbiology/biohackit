# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The committed demo dataset (x05 b3c1, b3c2): data/demo/personas.json, invented by hand and
marked synthetic (docs/DEMO-DATA.md).

The pipeline (extract_demo, build_personas) writes the same shape with post or sampled
values; the checks on it run on a file built here from fixture records.
"""

import json
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabReport, LabResult
from demo.distributions import build_distributions
from demo.extract import dumps
from demo.load import (
    LoadError,
    Persona,
    dataset_problems,
    load_personas,
    read_dataset,
)
from demo.models import DemoProvenance
from demo.personas import PERSONAS, build_personas
from protocols.models import (
    ActivationAcknowledgment,
    ExerciseProfile,
    ExerciseSessionEvent,
    IntakeEvent,
    NutritionAdherence,
    NutritionPlan,
    Protocol,
    ProtocolVersion,
    Therapy,
    TherapySessionEvent,
    TherapyType,
)
from substances.models import Product, ProductIngredient, Substance
from terminology.models import Source, Unit

DEMO_DIR = Path(django_settings.BASE_DIR).parent / "data" / "demo"
DATASET = DEMO_DIR / "personas.json"
DOC = DEMO_DIR.parent.parent / "docs" / "DEMO-DATA.md"
CORPUS = {"first_post_date": "2024-01-01", "last_post_date": "2024-03-01"}
NO_REMOVALS: frozenset[str] = frozenset()
TOTAL, HDL, LDL, TRIGLYCERIDES = "2093-3", "2085-9", "13457-7", "2571-8"
# The LOINC code and UCUM pairs the dataset may use (task x05 b3c1, LOINC 2.83).
ALLOWED_UNITS = {
    **dict.fromkeys(
        (TOTAL, HDL, LDL, TRIGLYCERIDES, "1884-6", "1558-6", "2160-0"), "mg/dL"
    ),
    "4548-4": "%",
    "30522-7": "mg/L",
    "1742-6": "U/L",
    "2276-4": "ng/mL",
    "1989-3": "ng/mL",
    "718-7": "g/dL",
    "3016-3": "m[IU]/L",
}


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
    personas = read_dataset(path).personas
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


def load_committed() -> str:
    out = StringIO()
    call_command("load_demo", personas=str(DATASET), stdout=out)
    return out.getvalue()


# scenario: product-walkthrough::committed-demo-dataset-passes-check-and-loads
# scenario: product-walkthrough::synthetic-personas-loaded-and-marked
def test_committed_dataset_loads_on_a_migrated_database(db):
    """No hand-made catalogue: load_demo creates the rows the file needs."""
    assert dataset_problems(DATASET) == []
    personas = read_dataset(DATASET).personas
    assert [(p["id"], p["title"]) for p in personas] == [
        (role, title) for role, title, _ in PERSONAS
    ]
    assert "skipped" not in load_committed()
    assert User.objects.filter(is_demo=True).count() == User.objects.count() == 3
    points = sum(len(lab["points"]) for p in personas for lab in p["labs"])
    assert LabResult.objects.count() == points > 0
    kinds = DemoProvenance.objects.filter(result__isnull=False).values_list("kind")
    assert list(kinds) == [("synthetic",)] * points


# scenario: product-walkthrough::load-demo-reload-idempotent
def test_committed_dataset_reload_leaves_the_same_counts(db):
    models = (
        *(User, Source, Unit, Biomarker, LabReport, LabResult, DemoProvenance),
        *(Substance, Product, ProductIngredient, Protocol, ProtocolVersion),
        *(ActivationAcknowledgment, IntakeEvent, NutritionPlan, NutritionAdherence),
        *(ExerciseProfile, ExerciseSessionEvent),
        *(TherapyType, Therapy, TherapySessionEvent),
    )
    load_committed()
    first = [m.objects.count() for m in models]
    assert "created" not in load_committed()
    assert [m.objects.count() for m in models] == first


# scenario: product-walkthrough::committed-demo-dataset-passes-check-and-loads
# scenario: product-walkthrough::synthetic-protocol-products-and-intakes-loaded
# scenario: product-walkthrough::demo-today-list-is-not-empty
def test_each_committed_persona_has_a_routine_and_something_due_today(db):
    load_committed()
    today = timezone.localdate()
    client = APIClient()
    for user in User.objects.all():
        assert Protocol.objects.get(owner=user).state == "active"
        assert Product.objects.filter(owner=user).exists()
        client.force_authenticate(user)
        response = client.get("/api/daily-log/today/", {"date": today.isoformat()})
        assert response.status_code == 200
        items = response.json()["items"]
        assert items
        assert "intake" in {i["kind"] for i in items}
        assert {i["state"] for i in items} == {None}
    states = IntakeEvent.objects.values_list("state", flat=True)
    assert set(states) == {"done", "partial", "skipped", "missed"}
    assert not IntakeEvent.objects.filter(due_date__gte=today).exists()


# scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
def test_the_self_tracker_has_an_intervention_without_a_schedule(db):
    load_committed()
    day = {"date": timezone.localdate().isoformat()}
    client = APIClient()
    named = {}
    for user in User.objects.all():
        client.force_authenticate(user)
        today = client.get("/api/daily-log/today/", day).json()
        rows = client.get("/api/daily-log/intakes/", day).json()["no_schedule"]
        assert today["no_schedule"] == rows
        named[user.username] = [(r["intervention"], r["schedule"]) for r in rows]
        assert not {r["intervention"] for r in rows} & {
            i["name"] for i in today["items"]
        }
        gaps = client.get("/api/planner/plan/").json()["gaps"]
        unlinked = [g for g in gaps if g["code"] == "not_linked"]
        assert sum("Herbal tea" in json.dumps(gap) for gap in unlinked) == len(rows)
    assert named == {
        "self-tracker": [("Herbal tea", "some evenings, before bed")],
        "clinician-guided-protocol": [],
        "n-of-1-researcher": [],
    }


# scenario: product-walkthrough::demo-today-list-is-not-empty
@pytest.mark.parametrize("days", [0, 20])
def test_each_committed_persona_marks_and_clears_an_intake_after_the_load(
    db, monkeypatch, days
):
    load_committed()
    history = list(
        IntakeEvent.objects.exclude(state=None)
        .order_by("pk")
        .values_list("pk", "state", "state_set_at", "demo_provenance__kind")
    )
    assert {row[3] for row in history} == {"synthetic"}
    day = timezone.localdate() + timedelta(days=days)
    monkeypatch.setattr(timezone, "localdate", lambda: day)
    client = APIClient()

    def intakes() -> dict[str, str | None]:
        answer = client.get("/api/daily-log/today/", {"date": day.isoformat()})
        items = answer.json()["items"]
        return {i["mark_url"]: i["state"] for i in items if i["kind"] == "intake"}

    for user in User.objects.all():
        client.force_authenticate(user)
        due = intakes()
        assert due and set(due.values()) == {None}, user.username
        first = next(iter(due))
        assert client.put(first, {"state": "done"}, format="json").status_code == 200
        assert intakes() == {**due, first: "done"}
        assert client.delete(first).status_code == 204
        assert intakes() == due
    kept = IntakeEvent.objects.exclude(state=None).order_by("pk")
    fields = ("pk", "state", "state_set_at", "demo_provenance__kind")
    assert list(kept.values_list(*fields)) == history


# scenario: product-walkthrough::demo-dose-without-a-read-source-refused
def test_each_committed_dose_has_its_label_in_the_docs():
    """The address, the day and the quoted sentence of each label, also in DEMO-DATA.md."""
    text = " ".join(DOC.read_text(encoding="utf-8").split())
    for persona in read_dataset(DATASET).personas:
        for product in persona["products"]:
            for key in ("label_source", "label_fetched_on", "dose_quote"):
                assert product[key] in text


def test_committed_doses_agree_with_the_contents_of_the_label():
    """Dose times intakes a day = amount in one unit times units a day."""
    for persona in read_dataset(DATASET).personas:
        products = {p["id"]: p for p in persona["products"]}
        for item in persona["protocol"]["interventions"]:
            if "dose" not in item:  # only words: nothing to compare with a label
                continue
            assert item["timing"]["period"] == 1 and item["timing"]["periodUnit"] == "d"
            (content,) = (
                i
                for i in products[item["product"]]["ingredients"]
                if i["substance_name"] == item["substance_name"]
            )
            assert content["ucum"] == item["ucum"]
            assert Decimal(item["dose"]) * item["timing"]["frequency"] == Decimal(
                content["amount_per_unit"]
            ) * Decimal(item["units_per_day"])


def test_committed_dataset_uses_only_the_listed_codes_and_units():
    labs = [lab for p in read_dataset(DATASET).personas for lab in p["labs"]]
    for lab in labs:
        assert ALLOWED_UNITS.get(lab["loinc_code"]) == lab["ucum"]
    names = read_dataset(DATASET).synthetic_analytes
    assert names is not None
    assert set(names) == {lab["loinc_code"] for lab in labs}


def test_committed_timelines_span_about_twelve_months():
    for persona in read_dataset(DATASET).personas:
        days = {
            date.fromisoformat(point["date"])
            for lab in persona["labs"]
            for point in lab["points"]
        }
        assert 4 <= len(days) <= 6
        assert max(days) <= date(2026, 12, 28)
        assert timedelta(days=300) <= max(days) - min(days) <= timedelta(days=366)


def test_committed_calculated_ldl_matches_the_other_lipids():
    """13457-7 = total - HDL - triglycerides / 5 (formula field of that LOINC row)."""
    checked = 0
    for persona in read_dataset(DATASET).personas:
        by_day: dict[str, dict[str, Decimal]] = {}
        for lab in persona["labs"]:
            for point in lab["points"]:
                values = by_day.setdefault(point["date"], {})
                values[lab["loinc_code"]] = Decimal(point["value"])
        for values in by_day.values():
            if not {TOTAL, HDL, LDL, TRIGLYCERIDES} <= set(values):
                continue
            expected = values[TOTAL] - values[HDL] - values[TRIGLYCERIDES] / 5
            assert abs(values[LDL] - expected) <= Decimal("0.5")
            checked += 1
    assert checked > 0


def test_demo_directory_holds_only_the_dataset_and_its_drafts():
    found = sorted(p.name for p in DEMO_DIR.rglob("*") if p.is_file())
    assert found == ["drafts.json", "personas.json"]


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

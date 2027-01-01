# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Invented demo data (x05 b3c1, b3c2a): the rules of the dataset check, the provenance
model, load_demo and the distributions builder. Codes such as 9999-1, "Substance A" and its
label are fixtures."""

import json
import subprocess
import sys
from collections.abc import Callable
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from core.models import Biomarker, BiomarkerRole, LabReport, LabResult
from demo.distributions import build_distributions
from demo.load import LoadError, _validate_provenance
from demo.models import DemoProvenance, current_provenance
from demo.personas import build_personas
from protocols.intake import set_intake_state
from protocols.models import ActivationAcknowledgment, IntakeEvent, Protocol
from substances.models import Product, Substance, SubstanceCode
from substances.products import update_product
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


# --- products, protocol and intakes ------------------------------------------------


def routine_dataset() -> Data:
    """One persona with two products, a running protocol and intakes (5 January to 5
    February): a daily and an every-other-day intervention."""
    data = dataset()

    def product(pid: str, name: str) -> Data:
        return {
            "id": pid,
            "name": f"Product of {name}",
            "label_source": f"https://api.ods.od.nih.gov/dsld/v9/label/{pid}",
            "label_fetched_on": "2026-12-01",
            "dose_quote": "Take one a day.",
            "ingredients": [
                {"substance_name": name, "amount_per_unit": "2.5", "ucum": "mg"}
            ],
            "provenance": dict(SYNTHETIC),
        }

    def use(pid: str, name: str, period: int) -> Data:
        return {
            "product": pid,
            "substance_name": name,
            "dose": "2.5",
            "ucum": "mg",
            "timing": {"frequency": 1, "period": period, "periodUnit": "d"},
            "units_per_day": "1",
            "provenance": dict(SYNTHETIC),
        }

    def run_of(index: int, first: str, last: str, state: str | None, **more: str):
        return {
            "intervention": index,
            "first_date": first,
            "last_date": last,
            "state": state,
            **more,
            "provenance": dict(SYNTHETIC),
        }

    data["personas"][0].update(
        products=[product("0000-a", "Substance A"), product("0000-b", "Substance B")],
        protocol={
            "level": "research",
            "in_effect_since": "2026-01-05",
            "interventions": [
                use("0000-a", "Substance A", 1),
                use("0000-b", "Substance B", 2),
            ],
        },
        intakes=[
            run_of(0, "2026-01-05", "2026-01-10", "done"),
            run_of(0, "2026-01-11", "2026-01-12", "partial", amount="1.5"),
            run_of(0, "2026-01-13", "2026-01-13", "skipped"),
            run_of(0, "2026-01-14", "2026-01-14", "missed"),
            run_of(0, "2026-01-15", "2026-01-16", None),
            run_of(1, "2026-01-05", "2026-01-09", "done"),
        ],
    )
    return data


def routine(data: Data) -> Data:
    persona: Data = data["personas"][0]
    return persona


def test_routine_file_passes_the_check(tmp_path):
    result = check(write(tmp_path, routine_dataset()))
    assert result.returncode == 0, result.stdout


# scenario: product-walkthrough::demo-dose-without-a-read-source-refused
@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("label_source", None, "no label address"),
        ("label_source", "https://forum.example.org/t/1", "no label address"),
        ("label_source", "http://api.ods.od.nih.gov/dsld/v9/label/1", "no label addr"),
        ("label_fetched_on", None, "no day on which its label was read"),
        ("label_fetched_on", "yesterday", "no day on which its label was read"),
        ("dose_quote", None, "no sentence quoted"),
        ("dose_quote", " ", "no sentence quoted"),
    ],
)
def test_dose_without_a_read_label_refused(db, tmp_path, key, value, message):
    data = routine_dataset()
    product = routine(data)["products"][0]
    if value is None:
        del product[key]
    else:
        product[key] = value
    path = write(tmp_path, data)
    result = check(path)
    assert result.returncode == 1
    assert f"{path}: product 0000-a: the dose has {message}" in result.stdout
    with pytest.raises(CommandError, match="fails the dataset check"):
        run(path)
    assert not User.objects.exists()


# scenario: product-walkthrough::demo-dose-without-a-read-source-refused
def test_dose_without_a_product_refused(tmp_path):
    data = routine_dataset()
    routine(data)["protocol"]["interventions"][0]["product"] = "0000-z"
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert "Substance A: the dose names no product of the persona" in result.stdout


def _in(*path: Any, **values: object) -> Callable[[Data], None]:
    """Set keys of the object at `path` inside the persona."""

    def change(data: Data) -> None:
        node: Any = routine(data)
        for step in path:
            node = node[step]
        node.update(values)

    return change


ITEM = ("protocol", "interventions", 0)


# scenario: product-walkthrough::incoherent-cross-module-reference
@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_in("protocol", threshold="1"), "protocol has an unknown key: threshold"),
        (_in("products", 0, post_url="x"), "product has an unknown key: post_url"),
        (_in(*ITEM, reference_range="1"), "unknown key: reference_range"),
        (_in("intakes", 0, pseudonym="x"), "intake has an unknown key: pseudonym"),
        (_in("products", 0, "ingredients", 0, max="1"), "unknown key: max"),
        (_in("products", 0, "ingredients", 0, ucum=1), "a value that is not text"),
        (_in("products", 0, "ingredients", 0, substance_name="C"), "not an ingredient"),
        (_in("products", 0, ingredients=[]), "lists no ingredient"),
        (_in("products", 1, id="0000-a"), "have the same id"),
        (_in("products", 0, provenance=SAMPLED), "a value of another origin"),
        (_in("intakes", 0, provenance={"kind": "synthetic"}), "lacks the note"),
        (_in(*ITEM, dose=2.5), "a dose, unit or count that is not text"),
        (_in(*ITEM, timing="daily"), "has no timing"),
        (lambda d: routine(d)["protocol"].pop("level"), "lacks the key level"),
        (_in("protocol", level="mild"), "no level"),
        (_in("protocol", in_effect_since="soon"), "bad in_effect_since"),
        (_in("protocol", in_effect_since="2026-01-04"), "2026-01-04 is outside its"),
        (_in("intakes", 5, last_date="2026-02-06"), "2026-02-06 is outside its lab"),
        (_in("intakes", 1, first_date="2026-01-12"), "a gap or an overlap"),
        (_in("intakes", 1, first_date="2026-01-10"), "a gap or an overlap"),
        (_in("intakes", 0, last_date="2026-01-01"), "a bad first or last date"),
        (_in("intakes", 5, intervention=2), "names no intervention of the protocol: 2"),
        (_in("intakes", 5, intervention=0), "intakes of intervention 1: none"),
        (_in("intakes", 0, state="taken"), "unknown state: taken"),
        (_in("intakes", 0, state=["done"]), "unknown state"),
        (_in("intakes", 0, amount="1"), "only for the state partial"),
        (_in("intakes", 1, amount=1), "an intake amount is text"),
        (_in(intakes=[]), "intakes must be a list that is not empty"),
        (_in(products=["x"]), "products holds something that is not an object"),
        (lambda d: routine(d).pop("intakes"), "only a part of products"),
        (_in(therapies=[{"provenance": SYNTHETIC}]), "both therapies and a protocol"),
        (_in(labs=[]), "has no lab date"),
        (lambda d: d.pop("synthetic"), "unknown key: products"),
    ],
)
def test_malformed_routine_refused(tmp_path, change, message):
    data = routine_dataset()
    change(data)
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert message in result.stdout
    assert "Traceback" not in result.stderr


def words_only(**changes: Any) -> Data:
    """The invented persona, with a third intervention that holds only words."""
    data = routine_dataset()
    words = {"name": "Substance C", "schedule": "some evenings, before bed"}
    item = {**words, "provenance": dict(SYNTHETIC), **changes}
    routine(data)["protocol"]["interventions"].append(item)
    return data


# scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
def test_an_intervention_of_words_only_is_loaded_with_its_words(db, tmp_path):
    run(write(tmp_path, words_only()))
    protocol = Protocol.objects.get()
    words = {key: value for key, value in protocol.interventions[2].items() if value}
    assert words == {"name": "Substance C", "schedule": "some evenings, before bed"}
    assert current_provenance(protocol)[2].kind == "synthetic"
    assert not IntakeEvent.objects.filter(intervention_key="2").exists()
    assert not Substance.objects.filter(name="Substance C").exists()


def _without(key: str) -> Data:
    data = words_only()
    del routine(data)["protocol"]["interventions"][2][key]
    return data


def _with_intakes() -> Data:
    data = words_only()
    routine(data)["intakes"][5]["intervention"] = 2
    return data


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (words_only(dose="1"), "has an unknown key: dose"),
        (words_only(product="0000-a"), "has an unknown key: product"),
        (words_only(catalog_entry="alpha"), "has an unknown key: catalog_entry"),
        (words_only(provenance=SAMPLED), "a value of another origin"),
        (words_only(name="Substance C 5 mg"), "the name must be plain words"),
        (words_only(name=None), "the name must be plain words"),
        (words_only(schedule="2 a day"), "the schedule must be plain words"),
        (words_only(schedule=""), "the schedule must be plain words"),
        (words_only(schedule=["x"]), "the schedule must be plain words"),
        (_without("schedule"), "lacks the key schedule"),
        (_without("provenance"), "no provenance block"),
        (_with_intakes(), "names an intervention without a schedule: 2"),
    ],
)
def test_a_wrong_intervention_of_words_only_is_refused(tmp_path, data, message):
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert message in result.stdout
    assert "Traceback" not in result.stderr


# scenario: product-walkthrough::synthetic-protocol-products-and-intakes-loaded
def test_products_and_protocol_loaded_from_the_file(db, tmp_path):
    out = run(write(tmp_path, routine_dataset()))
    assert "created 2 substances (name only" in out
    intakes = IntakeEvent.objects.count()
    assert f"2 products, 1 active protocols, {intakes} intakes" in out
    assert "skipped" not in out
    assert not SubstanceCode.objects.exists()
    user = User.objects.get()
    product = Product.objects.get(name="Product of Substance A")
    assert product.owner == user
    assert product.label_source.endswith("/0000-a")
    assert product.label_fetched_on == date(2026, 12, 1)
    ingredient = product.ingredients.get()
    assert (ingredient.substance.name, ingredient.unit) == ("Substance A", "mg")
    assert format(ingredient.amount_per_unit, "f").rstrip("0") == "2.5"
    protocol = Protocol.objects.get()
    assert (protocol.owner, protocol.state) == (user, "active")
    assert protocol.level == "research"
    assert protocol.in_effect_since == protocol.tracked_since == date(2026, 1, 5)
    assert protocol.interventions[0] == {
        "name": "Substance A",
        "amount": "2.5",
        "unit": "mg",
        "schedule": "daily",
        "product_id": product.pk,
        "units_per_day": "1",
        "cadence": {
            "mode": "daily",
            "times_per_day": 1,
            "days_of_week": None,
            "interval_days": None,
        },
        "cadence_start": "2026-01-05",
    }
    second = protocol.interventions[1]
    assert second["schedule"] == "every other day"
    assert (second["cadence"]["mode"], second["cadence"]["interval_days"]) == (
        "interval",
        2,
    )
    assert second["cadence_start"] == "2026-01-05"
    assert ActivationAcknowledgment.objects.get().level == "research"


# scenario: product-walkthrough::synthetic-protocol-products-and-intakes-loaded
def test_intakes_have_the_state_and_the_day_of_the_file(db, tmp_path):
    run(write(tmp_path, routine_dataset()))
    today = timezone.localdate()
    past = IntakeEvent.objects.filter(due_date__lt=today)
    states = past.filter(intervention_key="0").values_list("due_date__day", "state")
    assert dict(states) == {
        **dict.fromkeys(range(5, 11), "done"),
        **dict.fromkeys((11, 12), "partial"),
        13: "skipped",
        14: "missed",
    }  # nobody marked the intakes of 15 and 16 January, so they are not stored
    other = past.filter(intervention_key="1").values_list("due_date__day", "state")
    assert dict(other) == {5: "done", 7: "done", 9: "done"}
    for event in past:
        noon = datetime(2026, 1, event.due_date.day, 12, tzinfo=UTC)
        assert (event.state_set_at, event.state_set_by) == (noon, event.owner)
    partial = past.filter(state="partial").first()
    assert partial is not None
    assert (str(partial.entered_amount.normalize()), partial.entered_unit) == (
        "1.5",
        "mg",
    )


# scenario: product-walkthrough::demo-today-list-is-not-empty
def test_only_the_marks_of_the_file_are_stored(db, tmp_path):
    for _ in range(2):  # a second load gives the same rows
        run(write(tmp_path, routine_dataset()))
        assert IntakeEvent.objects.count() == 10 + 3
        assert not IntakeEvent.objects.filter(state=None).exists()
        assert not IntakeEvent.objects.filter(due_date__gt="2026-01-14").exists()


# scenario: product-walkthrough::demo-today-list-is-not-empty
def test_the_due_intakes_are_the_stored_days_of_the_file_and_go_on_after_it(
    db, tmp_path
):
    """The computed list and the marks of the loader come from the same cadence."""
    run(write(tmp_path, routine_dataset()))
    client = APIClient()
    client.force_authenticate(User.objects.get())
    today = timezone.localdate()

    def shown(day: date) -> list[tuple[str, str | None]]:
        answer = client.get("/api/daily-log/intakes/", {"date": day.isoformat()})
        rows = [i for g in answer.json()["groups"] for i in g["intakes"]]
        return sorted((i["intervention_key"], i["state"]) for i in rows)

    last = date(2026, 1, 9)  # the last day on which the file has both interventions
    for day in (last - timedelta(days=n) for n in range(5)):
        stored = IntakeEvent.objects.filter(due_date=day)
        assert shown(day) == sorted(stored.values_list("intervention_key", "state"))
    assert shown(date(2026, 1, 15)) == [("0", None), ("1", None)]  # a null run
    assert ("0", None) in shown(today)
    later = [shown(today + timedelta(days=n)) for n in (20, 21)]
    assert sorted(map(len, later)) == [1, 2]


# scenario: product-walkthrough::synthetic-protocol-products-and-intakes-loaded
def test_each_routine_record_has_one_synthetic_provenance_row(db, tmp_path):
    run(write(tmp_path, routine_dataset()))
    rows = DemoProvenance.objects.filter(result__isnull=True)
    assert set(rows.values_list("kind", "note")) == {("synthetic", NOTE)}
    assert rows.filter(product__isnull=False).count() == Product.objects.count() == 2
    assert rows.filter(intake__isnull=False).count() == IntakeEvent.objects.count()
    assert rows.filter(protocol__isnull=False).count() == 2
    assert len(current_provenance(Protocol.objects.get())) == 2


def test_provenance_row_needs_exactly_one_target(db, tmp_path):
    run(write(tmp_path, routine_dataset()))
    row = DemoProvenance.objects.filter(product__isnull=False).first()
    free = IntakeEvent.objects.first()
    assert row is not None and free is not None
    free.demo_provenance.delete()
    for change in ({"intake": free}, {"product": None}, {"intervention_index": 1}):
        with pytest.raises(IntegrityError), transaction.atomic():
            DemoProvenance.objects.filter(pk=row.pk).update(**change)


def test_product_and_intake_changed_by_the_user_lose_their_provenance(db, tmp_path):
    run(write(tmp_path, routine_dataset()))
    before = DemoProvenance.objects.count()
    event = IntakeEvent.objects.filter(state="done").first()
    product = Product.objects.first()
    assert event is not None and product is not None
    set_intake_state(event, event.owner, "missed")
    update_product(product, {"name": "Typed by the user"})
    assert DemoProvenance.objects.count() == before - 2
    assert not DemoProvenance.objects.filter(intake=event).exists()
    assert not DemoProvenance.objects.filter(product=product).exists()


@pytest.mark.parametrize("method", ["post", "patch", "delete"])
def test_product_loses_its_provenance_when_an_ingredient_changes(db, tmp_path, method):
    run(write(tmp_path, routine_dataset()))
    before = DemoProvenance.objects.count()
    product = Product.objects.get(name="Product of Substance A")
    assert DemoProvenance.objects.filter(product=product).exists()
    url = f"/api/substances/products/{product.pk}/ingredients/"
    body: Data = {"amount_per_unit": "3", "unit": "mg"}
    if method == "post":
        added = Substance.objects.create(name="Substance C")
        body |= {"substance": added.pk, "label_source": product.label_source}
    else:
        url += f"{product.ingredients.get().pk}/"
    client = APIClient()
    client.force_authenticate(product.owner)
    response = getattr(client, method)(url, body, format="json")
    assert response.status_code in (200, 201, 204)
    # Only the row of this product goes: the other product keeps its own.
    assert not DemoProvenance.objects.filter(product=product).exists()
    assert DemoProvenance.objects.count() == before - 1


def test_existing_substance_is_used_and_not_changed(db, tmp_path):
    own = Substance.objects.create(name="substance a")
    assert "created 1 substances" in run(write(tmp_path, routine_dataset()))
    assert Protocol.objects.get().interventions[0]["name"] == "substance a"
    own.refresh_from_db()
    assert own.name == "substance a"


def _reaches_today(data: Data) -> None:
    today = timezone.localdate().isoformat()
    routine(data)["labs"][0]["points"][0]["date"] = today
    routine(data)["intakes"][5]["last_date"] = today


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_reaches_today, "must end before the load day"),
        (_in(*ITEM, timing={"frequency": 5}), "timing is not in the list"),
        (_in(*ITEM, dose="1e3"), "protocol cannot be stored"),
        (_in("products", 0, label_fetched_on="2999-01-01"), "product 0000-a cannot be"),
        (_in("intakes", 1, amount="1e3"), "an intake cannot be stored"),
    ],
)
def test_routine_that_cannot_be_stored_changes_nothing(db, tmp_path, change, message):
    data = routine_dataset()
    change(data)
    with pytest.raises(CommandError, match=message):
        run(write(tmp_path, data))
    assert not User.objects.exists()
    assert not Product.objects.exists()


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

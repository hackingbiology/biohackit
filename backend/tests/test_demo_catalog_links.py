# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What the demo personas take and the evidence catalog (E01 t8a). The reviews are invented;
only the slugs and names of the committed file are real."""

import json
import re
from collections.abc import Callable
from datetime import date
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.db.models import Model
from django.utils import timezone

from accounts.models import User
from catalog.models import Entry
from core.models import LabReport, LabResult
from demo.load import dataset_problems, read_dataset
from demo.models import DemoProvenance, current_provenance
from protocols.models import (
    ExerciseSessionEvent,
    IntakeEvent,
    NutritionAdherence,
    Protocol,
    TherapySessionEvent,
)
from substances.models import Product, ProductIngredient, Substance, SubstanceSynonym
from substances.synonyms import accept_by_rule
from tests.test_catalog import load as load_catalog
from tests.test_catalog import review
from tests.test_committed_demo_dataset import DATASET, DOC
from tests.test_synthetic_demo_data import ITEM, SAMPLED, routine_dataset, write

Data = dict[str, Any]
# The names an invented catalog gives to the entries of the committed file. Each holds,
# as another name, the name that the file uses.
ENTRIES = {
    "vitamin_d": ("Vitamin D", "Vitamin D3"),
    "metformin": ("Metformin", "Metformin Hydrochloride"),
    "creatine": ("Creatine", "Creatine Monohydrate"),
}
RECORDS: tuple[type[Model], ...] = (
    *(User, LabReport, LabResult, Product, ProductIngredient, Protocol, IntakeEvent),
    *(NutritionAdherence, ExerciseSessionEvent, TherapySessionEvent, DemoProvenance),
)


@pytest.fixture(autouse=True)
def password(settings: Any) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"


@pytest.fixture
def one_day(monkeypatch: pytest.MonkeyPatch) -> None:
    """One load day for the whole test. Each load reads the current day, so two loads on
    the two sides of midnight UTC give different records."""
    monkeypatch.setattr(timezone, "localdate", lambda: date(2026, 12, 31))


def load_demo(path: Path = DATASET) -> str:
    out = StringIO()
    call_command("load_demo", personas=str(path), stdout=out)
    return out.getvalue()


def link() -> None:
    call_command("link_substances", offline=True, stdout=StringIO())


def import_entries() -> None:
    load_catalog(
        *(
            review(slug, name, alternate_names=[other])
            for slug, (name, other) in ENTRIES.items()
        )
    )


def accept_the_names_of_the_file() -> None:
    """What the rule does when a second source confirms these names."""
    for _, other in ENTRIES.values():
        for synonym in SubstanceSynonym.objects.filter(name=other):
            accept_by_rule(synonym, ["https://example.org/1", "https://example.org/2"])


def state() -> tuple[Any, ...]:
    """The counts of the persona records, and the values that must not change."""
    return (
        [model._default_manager.count() for model in RECORDS],
        sorted(LabResult.objects.values_list("reported_value", "reported_unit")),
        sorted(
            IntakeEvent.objects.values_list(
                "owner__username", "intervention_key", "due_date", "state"
            ),
            key=str,
        ),
        sorted(
            ProductIngredient.objects.values_list(
                "product__owner__username", "substance__name", "amount_per_unit"
            )
        ),
        sorted(i["name"] for p in Protocol.objects.all() for i in p.interventions),
    )


def file_items(path: Path = DATASET) -> dict[str, list[Data]]:
    return {
        p["id"]: p["protocol"]["interventions"] for p in read_dataset(path).personas
    }


def one_entry(tmp_path: Path, **changes: Any) -> Path:
    """The invented persona, whose first intervention names the entry `alpha`."""
    data = routine_dataset()
    data["personas"][0]["protocol"]["interventions"][0].update(
        {"catalog_entry": "alpha", **changes}
    )
    return write(tmp_path, data)


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
def test_each_intervention_with_a_slug_gets_the_substance_of_its_entry(db):
    import_entries()
    link()
    out = load_demo()
    linked = 0
    for persona, items in file_items().items():
        protocol = Protocol.objects.get(owner__username=persona)
        for item, stored in zip(items, protocol.interventions, strict=True):
            assert stored["name"] == item.get("substance_name", item.get("name"))
            if "catalog_entry" in item:
                entry = Entry.objects.get(slug=item["catalog_entry"])
                assert stored["substance_id"] == entry.substance_id is not None
                linked += 1
            else:
                assert "substance_id" not in stored
        # The provenance still vouches for each intervention as it was stored.
        assert len(current_provenance(protocol)) == len(items)
    assert linked > 0
    assert f"{linked} interventions linked to their catalog entry, 0 links miss" in out


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
def test_an_empty_catalog_is_counted_and_stops_nothing(db):
    expected = sum(
        "catalog_entry" in i for items in file_items().values() for i in items
    )
    assert expected > 0
    out = load_demo()
    assert (
        f"0 interventions linked to their catalog entry, {expected} links miss" in out
    )
    stored = [i for p in Protocol.objects.all() for i in p.interventions]
    assert not any("substance_id" in item for item in stored)


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
def test_an_entry_that_is_not_linked_or_withdrawn_gives_no_link(db, tmp_path):
    path = one_entry(tmp_path)
    load_catalog(review("alpha"), review("beta"))
    assert "1 links missing" in load_demo(path)  # not linked yet
    link()
    assert "0 links missing" in load_demo(path)
    assert "substance_id" in Protocol.objects.get().interventions[0]
    load_catalog(review("beta"), accept_withdrawals=True)
    assert Entry.objects.get(slug="alpha").substance_id is not None
    assert "1 links missing" in load_demo(path)
    assert "substance_id" not in Protocol.objects.get().interventions[0]


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
def test_an_entry_is_never_looked_for_by_name(db, tmp_path):
    load_catalog(review("other", "Substance A"))
    link()
    assert "1 links missing" in load_demo(one_entry(tmp_path))


# scenario: product-walkthrough::the-demo-loads-before-and-after-the-catalog-is-linked
@pytest.mark.parametrize(
    "steps",
    [
        (import_entries, link, load_demo, accept_the_names_of_the_file, load_demo),
        (load_demo, import_entries, link, load_demo),
        (import_entries, link, accept_the_names_of_the_file, load_demo),
        (
            *(load_demo, import_entries, link, load_demo),
            *(accept_the_names_of_the_file, load_demo, link, load_demo),
        ),
    ],
    ids=["link-load-accept", "load-link", "accept-before-load", "all"],
)
def test_the_demo_is_the_same_in_every_order(
    db, one_day: None, steps: tuple[Callable[[], Any], ...]
):
    seen = []
    for step in steps:
        step()
        if step is load_demo:
            seen.append((state(), Substance.objects.filter(name__in=NAMES).count()))
    # What a load on a database without a catalog gives.
    Entry.objects.update(substance=None)
    SubstanceSynonym.objects.all().delete()
    Substance.objects.exclude(name__in=NAMES).delete()
    load_demo()
    assert all(found == (state(), len(NAMES)) for found in seen)


NAMES = {
    ingredient["substance_name"]
    for persona in read_dataset(DATASET).personas
    for product in persona["products"]
    for ingredient in product["ingredients"]
}


# scenario: product-walkthrough::the-demo-loads-before-and-after-the-catalog-is-linked
def test_an_accepted_synonym_does_not_rename_what_the_label_says(db):
    import_entries()
    link()
    accept_the_names_of_the_file()
    load_demo()
    protocol = Protocol.objects.get(owner__username="clinician-guided-protocol")
    item = protocol.interventions[0]
    ingredient = ProductIngredient.objects.get(product=item["product_id"])
    assert item["name"] == ingredient.substance.name == "Metformin hydrochloride"
    assert Substance.objects.get(pk=item["substance_id"]).name == "Metformin"


# scenario: product-walkthrough::the-demo-loads-before-and-after-the-catalog-is-linked
def test_the_oldest_of_several_substances_with_the_name_is_used(db, tmp_path):
    first = Substance.objects.create(name="substance a")
    Substance.objects.create(name="Substance A")
    path = one_entry(tmp_path)
    for _ in range(2):
        load_demo(path)
        product = Product.objects.get(name="Product of Substance A")
        assert product.ingredients.get().substance == first
    assert Substance.objects.count() == 3  # and "Substance B"


# scenario: product-walkthrough::the-demo-loads-before-and-after-the-catalog-is-linked
def test_an_entry_with_the_name_of_the_file_is_reused_unless_it_is_ambiguous(
    db, tmp_path
):
    path = one_entry(tmp_path)
    load_catalog(
        review("alpha", "Substance A"),
        review("beta", "Substance B"),
        ambiguous={"beta": ["Substance B"]},
    )
    link()
    for _ in range(2):
        load_demo(path)
        used = {p.name: p.ingredients.get().substance_id for p in Product.objects.all()}
        alpha, beta = Entry.objects.order_by("slug")
        assert used["Product of Substance A"] == alpha.substance_id
        # The name of beta waits for a review, so the file gets a substance of its own.
        assert used["Product of Substance B"] != beta.substance_id
        assert Substance.objects.count() == 3


# --- the key in the file --------------------------------------------------------------


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
@pytest.mark.parametrize(
    "slug",
    [
        *("", " ", "Alpha", "alpha beta", "alpha/", "../alpha", "alpha\n", "_alpha"),
        *("https://evipedia.ai/alpha", "alpha__beta", "a" * 101, None, 1, ["alpha"]),
    ],
)
def test_a_wrong_slug_is_refused(tmp_path, slug):
    problems = dataset_problems(one_entry(tmp_path, catalog_entry=slug))
    assert problems == [
        "intervention Substance A: catalog_entry is not the slug of an entry"
    ]


def test_a_well_formed_slug_is_accepted(tmp_path):
    for slug in ("alpha", "alpha_2", "3-alpha", "a" * 100):
        assert dataset_problems(one_entry(tmp_path, catalog_entry=slug)) == []


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
def test_the_key_is_refused_in_a_file_that_is_not_synthetic(tmp_path):
    path = one_entry(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["synthetic"]
    problems = dataset_problems(write(tmp_path, data))
    assert "a persona has an unknown key: protocol" in problems
    persona = data["personas"][0]
    for key in ("products", "protocol", "intakes"):
        del persona[key]
    persona["therapies"] = [{"catalog_entry": "alpha", "provenance": SAMPLED}]
    problems = dataset_problems(write(tmp_path, data))
    assert "a persona therapy has an unknown key: catalog_entry" in problems


@pytest.mark.parametrize("place", [("products", 0), ("products", 0, "ingredients", 0)])
def test_the_key_is_refused_outside_an_intervention(tmp_path, place):
    data = routine_dataset()
    node: Any = data["personas"][0]
    for step in place:
        node = node[step]
    assert place != ITEM
    node["catalog_entry"] = "alpha"
    problems = dataset_problems(write(tmp_path, data))
    assert any("unknown key: catalog_entry" in p for p in problems)


# scenario: product-walkthrough::a-persona-s-substance-leads-to-its-catalog-entry
def test_the_docs_list_each_slug_and_each_name_without_one():
    text = DOC.read_text(encoding="utf-8")
    section = text.split("### Catalog entries\n")[1].split("\n### ")[0]
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in section.splitlines()
        if line.startswith("| ")
    ][2:]
    listed = {row[0]: row for row in rows}
    slugs = {
        item["substance_name"]: item.get("catalog_entry")
        for items in file_items().values()
        for item in items
        if "substance_name" in item
    }
    assert set(listed) == NAMES
    for name, (_, slug, address, day, reason) in listed.items():
        assert reason
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", day)
        if slugs.get(name):
            assert slug == f"`{slugs[name]}`"
            assert address == f"<https://evipedia.ai/{slugs[name]}>"
        else:
            assert slug == "none"

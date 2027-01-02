# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What a person takes, on one page (MVP1 1.3 part 1). Every row is invented, except in the
last tests, which load the committed demo data."""

import json
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from io import StringIO
from typing import Any

import pytest
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from demo.load import read_dataset
from protocols.models import Protocol, ProtocolVersion
from substances.models import Product, ProductIngredient, Substance
from tests.contracts import assert_matches_contract, check, load_contract
from tests.test_catalog import load as load_catalog
from tests.test_catalog import review
from tests.test_committed_demo_dataset import DATASET

URL = "/api/protocols/taking/"
CONTRACT = load_contract(check.DEFAULT_ROOT / "m03" / "api.json")
DAY = date(2026, 3, 2)
SOURCE = "synthetic label"
DAILY = {
    "mode": "daily",
    "times_per_day": 1,
    "days_of_week": None,
    "interval_days": None,
}
Item = dict[str, Any]
Data = dict[str, Any]

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner() -> User:
    user: User = User.objects.create_user(email="owner@example.com", password=None)
    return user


@pytest.fixture
def other() -> User:
    user: User = User.objects.create_user(email="other@example.com", password=None)
    return user


def item(name: str, **extra: Any) -> Item:
    return {"name": name, "amount": "", "unit": "", "schedule": "", **extra}


def protocol(
    owner: User,
    title: str,
    *versions: tuple[int, str, list[Item]],
    since: date | None = None,
) -> Protocol:
    """A protocol with one version for each (days after DAY, state, interventions);
    without a version it is a draft."""
    made = Protocol.objects.create(
        owner=owner,
        title=title,
        state=versions[-1][1] if versions else "draft",
        tracked_since=DAY,
        in_effect_since=since,
        interventions=versions[-1][2] if versions else [item("Draft item")],
    )
    for number, (offset, state, items) in enumerate(versions, start=1):
        ProtocolVersion.objects.create(
            protocol=made,
            number=number,
            snapshot={"state": state, "interventions": items},
            created_at=datetime(2026, 3, 2, 12, tzinfo=UTC) + timedelta(days=offset),
            actor=owner,
            reason="synthetic",
        )
    return made


def product(
    owner: User, name: str, *ingredients: tuple[Substance, str | None, str | None]
) -> Product:
    made = Product.objects.create(
        owner=owner, name=name, label_source=SOURCE, label_fetched_on=DAY
    )
    for substance, amount, unit in ingredients:
        ProductIngredient.objects.create(
            product=made,
            substance=substance,
            amount_per_unit=amount,
            unit=unit,
            label_source=SOURCE,
        )
    return made


def uses(name: str, of: Product, units: str = "1", **extra: Any) -> Item:
    return item(name, product_id=of.pk, units_per_day=units, **extra)


def substance(name: str) -> Substance:
    return Substance.objects.create(name=name)


def ask(user: User, day: date = DAY) -> Data:
    client = APIClient()
    client.force_authenticate(user)
    response = client.get(URL, {"date": day.isoformat()})
    assert response.status_code == 200, response.content
    body: Data = response.json()
    assert_matches_contract(CONTRACT, "GET", URL, 200, body)
    return body


def names(rows: list[Data]) -> list[str]:
    return [row["name"] for row in rows]


def amounts(body: Data) -> dict[str, list[tuple[str, str]]]:
    return {
        row["name"]: [(a["amount"], a["unit"]) for a in row["amounts"]]
        for row in body["totals"]
    }


def reasons(body: Data) -> list[tuple[str, str]]:
    return [(row["name"], row["reason"]) for row in body["not_counted"]]


# scenario: protocols::everything-in-use-is-on-one-page
def test_everything_in_use_is_listed_with_dose_rhythm_and_first_day(owner, other):
    one = protocol(
        owner,
        "Protocol P",
        (
            0,
            "active",
            [
                item("Item A", amount="2.50", unit="mg", cadence=DAILY),
                item("Item B", schedule="some evenings"),
            ],
        ),
        since=date(2026, 1, 5),
    )
    weight = {"basis": "per_body_weight", "provenance": "human-derived"}
    two = protocol(
        owner,
        "Protocol Q",
        (0, "active", [item("Item C", amount="1", unit="mg/kg", **weight)]),
    )
    protocol(owner, "Draft")
    protocol(owner, "Over", (-9, "active", [item("X")]), (-1, "completed", [item("X")]))
    protocol(other, "Theirs", (0, "active", [item("Their item")]))
    body = ask(owner)
    assert body["date"] == "2026-03-02"
    assert body["paused"] == []
    assert body["in_use"][0] == {
        "protocol": one.pk,
        "protocol_title": "Protocol P",
        "position": 0,
        "name": "Item A",
        "dose": {
            "amount": "2.50",
            "unit": "mg",
            "basis": "absolute",
            "provenance": "",
            "provenance_source": "",
        },
        "schedule": "",
        "cadence": DAILY,
        "as_needed": False,
        "product": None,
        "substance": None,
        "since": "2026-01-05",
    }
    second, third = body["in_use"][1:]
    assert (second["name"], second["position"], second["schedule"]) == (
        "Item B",
        1,
        "some evenings",
    )
    assert (third["protocol"], third["since"]) == (two.pk, "2026-03-02")
    assert third["dose"]["basis"] == "per_body_weight"
    assert third["dose"]["absolute_dose"] is None


# scenario: protocols::everything-in-use-is-on-one-page
def test_a_new_version_keeps_the_first_day_and_the_day_chooses_the_version(owner):
    protocol(
        owner,
        "Protocol P",
        (0, "active", [item("Item A", amount="1", unit="mg")]),
        (4, "active", [item("Item B"), item("item a", amount="2", unit="mg")]),
    )

    def shown(offset: int) -> list[tuple[str, int, str, str]]:
        rows = ask(owner, DAY + timedelta(days=offset))["in_use"]
        return [
            (r["name"], r["position"], r["dose"]["amount"], r["since"]) for r in rows
        ]

    assert shown(-1) == []
    assert shown(3) == [("Item A", 0, "1", "2026-03-02")]
    assert shown(4) == [
        ("Item B", 0, "", "2026-03-06"),
        ("item a", 1, "2", "2026-03-02"),
    ]


# scenario: protocols::what-the-total-leaves-out-is-named
def test_what_has_not_started_is_listed_with_its_day_and_not_counted(owner):
    box = product(owner, "Product A", (substance("Substance A"), "2", "mg"))

    def starts(offset: int, units: str) -> Item:
        day = (DAY + timedelta(days=offset)).isoformat()
        return uses("Item A", box, units, cadence=DAILY, cadence_start=day)

    protocol(
        owner,
        "Protocol P",
        (0, "active", [starts(7, "1")]),
        (9, "active", [starts(9, "2")]),
        (12, "active", [starts(20, "3")]),
    )

    def shown(offset: int) -> tuple[str, Any, list[tuple[str, str]]]:
        body = ask(owner, DAY + timedelta(days=offset))
        [row] = body["in_use"]
        return row["since"], amounts(body), reasons(body)

    waiting = [("Item A", "not_started")]
    assert shown(6) == ("2026-03-09", {}, waiting)
    assert shown(7) == ("2026-03-09", {"Substance A": [("2", "mg")]}, [])
    # A change of dose with a new first day does not move the day it was first taken.
    assert shown(9) == ("2026-03-09", {"Substance A": [("4", "mg")]}, [])
    # Until a future day given again, nothing is asked, here as on Today.
    assert shown(12) == ("2026-03-22", {}, waiting)
    assert shown(20) == ("2026-03-09", {"Substance A": [("6", "mg")]}, [])


def test_a_first_day_moved_before_it_came_or_given_in_the_past(owner):
    def starts(name: str, offset: int) -> Item:
        day = (DAY + timedelta(days=offset)).isoformat()
        return item(name, cadence=DAILY, cadence_start=day)

    protocol(
        owner,
        "Protocol P",
        (0, "active", [starts("Moved", 5), starts("Past", -30)]),
        (3, "active", [starts("Moved", 8), starts("Past", -30)]),
    )
    rows = ask(owner, DAY + timedelta(days=10))["in_use"]
    assert [row["since"] for row in rows] == ["2026-03-10", "2026-03-02"]


def test_a_first_day_that_came_during_a_pause_is_not_the_day_it_was_first_taken(owner):
    start = (DAY + timedelta(days=10)).isoformat()
    waits = [item("Waits", cadence=DAILY, cadence_start=start), item("Taken before")]
    added = [*waits, item("Added in the pause")]
    protocol(
        owner,
        "Protocol P",
        (0, "active", waits),
        (5, "paused", added),
        (20, "active", added),
    )

    def shown(offset: int, group: str) -> list[str]:
        rows = ask(owner, DAY + timedelta(days=offset))[group]
        return [row["since"] for row in rows]

    # In the pause: the day given, the day first taken, the day it entered the protocol.
    planned = ["2026-03-12", "2026-03-02", "2026-03-07"]
    assert shown(6, "paused") == planned
    assert shown(12, "paused") == planned
    # Nothing was in use on 12 March: what waited was first taken when it resumed.
    resumed = ["2026-03-22", "2026-03-02", "2026-03-22"]
    assert shown(20, "in_use") == resumed
    assert shown(25, "in_use") == resumed


def test_the_substance_leads_to_its_catalog_entries_that_have_a_page(owner):
    load_catalog(review("alpha"))
    call_command("link_substances", offline=True, stdout=StringIO())
    linked = Substance.objects.get(catalog_entries__slug="alpha")
    plain = substance("Substance P")
    items = [
        item("Item A", substance_id=linked.pk),
        item("Item B", substance_id=plain.pk),
        item("Item C", substance_id=999999),
    ]
    protocol(owner, "Protocol P", (0, "active", items))
    first, second, third = [row["substance"] for row in ask(owner)["in_use"]]
    assert first["id"] == linked.pk
    assert [(e["slug"], e["state"]) for e in first["catalog_entries"]] == [
        ("alpha", "live")
    ]
    assert second == {"id": plain.pk, "name": "Substance P", "catalog_entries": []}
    assert third is None


# scenario: protocols::a-paused-item-is-listed-apart-and-not-counted
def test_paused_draft_and_completed_protocols_add_nothing(owner, other):
    a = substance("Substance A")
    box = product(owner, "Product A", (a, "2", "mg"))
    items = [uses("Item", box)]
    protocol(owner, "In use", (0, "active", items))
    protocol(owner, "Paused", (-5, "active", items), (-1, "paused", items))
    protocol(owner, "Over", (-5, "active", items), (-1, "completed", items))
    draft = protocol(owner, "Draft")
    Protocol.objects.filter(pk=draft.pk).update(interventions=items)
    theirs = product(other, "Their product", (a, "7", "mg"))
    protocol(other, "Theirs", (0, "active", [uses("Their item", theirs)]))
    body = ask(owner)
    assert [row["protocol_title"] for row in body["in_use"]] == ["In use"]
    assert [row["protocol_title"] for row in body["paused"]] == ["Paused"]
    assert body["paused"][0]["product"] == {"id": box.pk, "name": "Product A"}
    assert body["paused"][0]["since"] == "2026-02-25"
    assert amounts(body) == {"Substance A": [("2", "mg")]}
    assert body["not_counted"] == []
    assert "Their" not in str(body)


def test_a_paused_item_that_cannot_be_counted_is_not_named_in_the_total(owner):
    protocol(owner, "Paused", (0, "paused", [item("Item A")]))
    body = ask(owner)
    assert names(body["paused"]) == ["Item A"]
    assert (body["in_use"], body["totals"], body["not_counted"]) == ([], [], [])


# scenario: protocols::the-total-a-day-adds-only-equal-units
def test_one_substance_in_two_protocols_is_one_total_with_both_parts(owner):
    a = substance("Substance A")
    first = product(owner, "Product A", (a, "0.1", "mg"))
    second = product(owner, "Product B", (a, "1.25", "mg"))
    one = protocol(owner, "Protocol P", (0, "active", [uses("Item A", first, "3")]))
    two = protocol(
        owner, "Protocol Q", (0, "active", [item("Plain"), uses("Item B", second)])
    )
    body = ask(owner)
    assert amounts(body) == {"Substance A": [("1.55", "mg")]}
    parts = body["totals"][0]["amounts"][0]["contributions"]
    assert [
        (p["protocol"], p["position"], p["product_name"], p["per_day"]) for p in parts
    ] == [(one.pk, 0, "Product A", "0.3"), (two.pk, 1, "Product B", "1.25")]
    assert (parts[0]["units_per_day"], parts[0]["amount_per_unit"]) == ("3", "0.1")


# scenario: protocols::the-total-a-day-adds-only-equal-units
def test_unequal_units_give_two_amounts_and_nothing_is_converted(owner):
    a = substance("Substance A")
    first = product(owner, "Product A", (a, "1", "mg"))
    second = product(owner, "Product B", (a, "1000", "ug"))
    protocol(owner, "Protocol P", (0, "active", [uses("Item A", first)]))
    protocol(owner, "Protocol Q", (0, "active", [uses("Item B", second)]))
    assert amounts(ask(owner)) == {"Substance A": [("1", "mg"), ("1000", "ug")]}


def test_a_total_with_more_than_28_digits_is_exact(owner):
    a = substance("Substance A")
    # Two boxes, because one amount holds at most 15 digits in SQLite.
    big = product(owner, "Product A", (a, "100000000000000", "mg"))
    small = product(owner, "Product B", (a, "0.000000000001", "mg"))
    items = [uses("Big", big, "100000000"), uses("Small", small, "0.00001")]
    protocol(owner, "Protocol P", (0, "active", items))
    exact = "1" + "0" * 22 + "." + "0" * 16 + "1"
    assert amounts(ask(owner)) == {"Substance A": [(exact, "mg")]}


# scenario: protocols::what-the-total-leaves-out-is-named
def test_what_is_not_counted_is_named_with_its_reason(owner, other):
    a, b = substance("Substance A"), substance("Substance B")
    full = product(owner, "Product A", (a, "2", "mg"), (b, None, None))
    bare = product(owner, "Product B")
    theirs = product(other, "Their product", (a, "9", "mg"))
    items = [
        uses("Counted", full),
        item("No product"),
        item("No units", product_id=full.pk),
        uses("When needed", full, as_needed=True),
        uses("Nothing recorded", bare),
        uses("Not theirs to use", theirs),
    ]
    made = protocol(owner, "Protocol P", (0, "active", items))
    body = ask(owner)
    assert amounts(body) == {"Substance A": [("2", "mg")]}
    assert reasons(body) == [
        ("Counted", "no_label_amount"),
        ("No product", "no_product"),
        ("No units", "no_units_per_day"),
        ("When needed", "as_needed"),
        ("Nothing recorded", "no_ingredients"),
        ("Not theirs to use", "no_product"),
    ]
    assert body["not_counted"][0] == {
        "protocol": made.pk,
        "position": 0,
        "name": "Counted",
        "product": {"id": full.pk, "name": "Product A"},
        "substance": {"id": b.pk, "name": "Substance B"},
        "reason": "no_label_amount",
    }
    assert body["not_counted"][1]["product"] is None


def test_the_example_of_the_page_follows_the_contract():
    """The mobile gate and the Jest tests of the page read this invented answer."""
    example = DATASET.parents[2] / "frontend" / "e2e" / "fixtures" / "taking.json"
    [answer] = json.loads(example.read_text(encoding="utf-8"))["responses"]
    assert answer["pathname"] == URL
    assert_matches_contract(CONTRACT, "GET", URL, answer["status"], answer["body"])


def test_the_reasons_are_those_of_the_contract():
    from protocols.taking import NOT_COUNTED

    row = CONTRACT["components"]["schemas"]["TakingNotCounted"]
    assert row["properties"]["reason"]["enum"] == list(NOT_COUNTED)


@pytest.mark.parametrize("query", [{}, {"date": ""}, {"date": "2026-02-30"}])
def test_a_wrong_date_is_refused(owner, query):
    client = APIClient()
    client.force_authenticate(owner)
    response = client.get(URL, query)
    assert response.status_code == 400
    assert_matches_contract(CONTRACT, "GET", URL, 400, response.json())


def test_a_visitor_is_refused():
    response = APIClient().get(URL, {"date": DAY.isoformat()})
    assert response.status_code == 401
    assert_matches_contract(CONTRACT, "GET", URL, 401, response.json())


def test_the_page_only_reads(owner):
    client = APIClient()
    client.force_authenticate(owner)
    for send in (client.post, client.put, client.patch, client.delete):
        assert send(URL, {}, format="json").status_code == 405


def test_the_number_of_queries_does_not_grow(owner):
    load_catalog(review("alpha"))
    call_command("link_substances", offline=True, stdout=StringIO())
    linked = Substance.objects.get(catalog_entries__slug="alpha")

    def add(n: int) -> None:
        box = product(owner, f"Product {n}", (substance(f"Substance {n}"), "1", "mg"))
        items = [uses(f"Item {n}", box, substance_id=linked.pk)]
        protocol(owner, f"P{n}", (-3, "active", items), (-1, "active", items))

    def count() -> int:
        with CaptureQueriesContext(
            connection,
        ) as queries:
            ask(owner)
        return len(queries)

    add(1)
    before = count()
    for n in range(2, 21):
        add(n)
    assert len(ask(owner)["in_use"]) == 20
    assert count() == before


# --- the committed demo data ----------------------------------------------------------


@pytest.fixture
def demo(settings: Any) -> Callable[[str], Data]:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    call_command("load_demo", personas=str(DATASET), stdout=StringIO())
    return lambda name: ask(User.objects.get(username=name), timezone.localdate())


# scenario: protocols::everything-in-use-is-on-one-page
# scenario: protocols::the-total-a-day-adds-only-equal-units
def test_each_demo_persona_sees_their_products_and_exact_totals(demo):
    for persona in read_dataset(DATASET).personas:
        body = demo(persona["id"])
        items = persona["protocol"]["interventions"]
        assert names(body["in_use"]) == [
            i.get("substance_name", i.get("name")) for i in items
        ]
        since = {row["since"] for row in body["in_use"]}
        assert since == {persona["protocol"]["in_effect_since"]}
        boxes = {box["id"]: box for box in persona["products"]}
        expected: dict[tuple[str, str], Decimal] = {}
        for used in (i for i in items if "product" in i):
            for part in boxes[used["product"]]["ingredients"]:
                key = (part["substance_name"], part["ucum"])
                per_day = Decimal(part["amount_per_unit"]) * Decimal(
                    used["units_per_day"]
                )
                expected[key] = expected.get(key, Decimal(0)) + per_day
        found = {
            (name, unit): Decimal(amount)
            for name, rows in amounts(body).items()
            for amount, unit in rows
        }
        assert found == expected != {}
        assert reasons(body) == [
            (i["name"], "no_product") for i in items if "product" not in i
        ]


def test_fish_oil_and_omega_3_stay_two_lines(demo):
    assert amounts(demo("self-tracker")) == {
        "Vitamin D3": [("25", "ug")],
        "Fish oil": [("1000", "mg")],
        "Omega-3 fatty acids": [("300", "mg")],
    }

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The daily routine of a synthetic persona (x05 b3c2a): its products, its running protocol
and its intakes, written through the same services as the API.

A state is set only where the file gives one. The load day and the PENDING_DAYS after it
get due intakes with no state, so the Today list is not empty after the last date of the
file. Only this loader dates a mark or the tracking in the past. The shape of the file, its
dates and its cross-references were checked by tools/demo/check_dataset.py.
"""

from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from django.utils import timezone
from rest_framework.exceptions import (  # type: ignore[import-untyped]  # DRF ships no stubs
    ValidationError as ServiceValidationError,
)

from accounts.models import User
from core.cadence import MODE_DAILY, MODE_INTERVAL, Cadence
from protocols import services as protocol_services
from protocols.intake import generate_intake_events, set_intake_state
from protocols.models import IntakeEvent, Protocol, ProtocolVersion
from substances.models import Product, normalise_name
from substances.products import add_ingredient, create_product
from substances.services import SubstanceError

from .load_common import (
    LoadError,
    LoadSummary,
    Persona,
    Registry,
    provenance_row,
    timing_wording,
)
from .models import DemoProvenance, intervention_hash

PENDING_DAYS = 14
BATCH = 200
DAYS = {"d": 1, "wk": 7}


def clear_routine(user: User) -> None:
    """Remove the protocols, with their versions and intakes, and the products."""
    Protocol.objects.filter(owner=user).delete()
    Product.objects.filter(owner=user).delete()


def load_routine(
    user: User, persona: Persona, registry: Registry, summary: LoadSummary
) -> None:
    products = {
        item["id"]: _create_product(user, item, registry)
        for item in persona.get("products", [])
    }
    summary.products += len(products)
    if "protocol" not in persona:
        return
    today = timezone.localdate()
    if any(run["last_date"] >= today.isoformat() for run in persona["intakes"]):
        raise LoadError(f"{persona['id']}: the intakes must end before the load day")
    version = _start_protocol(user, persona, products, registry)
    summary.active_protocols += 1
    for index, item in enumerate(persona["protocol"]["interventions"]):
        runs = [run for run in persona["intakes"] if run["intervention"] == index]
        start = date.fromisoformat(persona["protocol"]["in_effect_since"])
        cadence = _cadence(item["timing"])
        for run in runs:
            events = generate_intake_events(
                version,
                str(index),
                cadence,
                start,
                date.fromisoformat(run["first_date"]),
                date.fromisoformat(run["last_date"]),
            )
            _mark(user, events, run, item["ucum"])
            summary.intakes += _vouch(events, run["provenance"])
        pending = generate_intake_events(
            version,
            str(index),
            cadence,
            start,
            today,
            today + timedelta(days=PENDING_DAYS),
        )
        summary.intakes += _vouch(pending, item["provenance"])


def _substance(name: str, registry: Registry) -> int:
    ids = registry.ids_by_name.get(normalise_name(name), frozenset())
    if len(ids) != 1:
        raise LoadError(f"'{name}' names {len(ids)} substances, not one")
    return next(iter(ids))


def _create_product(user: User, item: Mapping[str, Any], registry: Registry) -> Product:
    """The product as its label declares it, with the address and the day of reading."""
    try:
        product = create_product(
            user,
            {key: item[key] for key in ("name", "label_source", "label_fetched_on")},
        )
        for ingredient in item["ingredients"]:
            add_ingredient(
                product,
                {
                    "substance": _substance(ingredient["substance_name"], registry),
                    "amount_per_unit": ingredient["amount_per_unit"],
                    "unit": ingredient["ucum"],
                    "label_source": item["label_source"],
                },
            )
    except SubstanceError as exc:
        raise LoadError(f"product {item['id']} cannot be stored: {exc}") from exc
    provenance_row(item["provenance"], product=product).save()
    return product


def _intervention(
    item: Mapping[str, Any], products: Mapping[str, Product], registry: Registry
) -> dict[str, Any]:
    wording = timing_wording(item["timing"])
    if wording is None:
        raise LoadError(f"{item['substance_name']}: the timing is not in the list")
    return {
        "name": registry.names[_substance(item["substance_name"], registry)],
        "amount": item["dose"],
        "unit": item["ucum"],
        "schedule": wording,
        "product_id": products[item["product"]].pk,
        "units_per_day": item["units_per_day"],
    }


def _start_protocol(
    user: User, persona: Persona, products: Mapping[str, Product], registry: Registry
) -> ProtocolVersion:
    """A protocol already running, at the level the file gives (Q2873)."""
    plan = persona["protocol"]
    items = plan["interventions"]
    try:
        protocol, version = protocol_services.create(
            user,
            {
                "title": persona["title"],
                "level": plan["level"],
                "in_effect_since": plan["in_effect_since"],
                "already_running": True,
                "acknowledge": True,
                "interventions": [_intervention(i, products, registry) for i in items],
            },
        )
    except ServiceValidationError as exc:
        raise LoadError(
            f"{persona['id']} protocol cannot be stored: {exc.detail}"
        ) from exc
    if version is None:
        raise LoadError(f"{persona['id']} protocol did not start")
    # The intakes begin on that day, so the protocol is tracked since then.
    Protocol.objects.filter(pk=protocol.pk).update(
        tracked_since=protocol.in_effect_since
    )
    for index, (item, stored) in enumerate(
        zip(items, protocol.interventions, strict=True)
    ):
        provenance_row(
            item["provenance"],
            protocol=protocol,
            intervention_index=index,
            intervention_hash=intervention_hash(stored),
        ).save()
    return version


def _cadence(timing: Mapping[str, Any]) -> Cadence:
    """The cadence of a FHIR Timing of the closed list."""
    days = timing["period"] * DAYS[timing["periodUnit"]]
    if days == 1:
        return Cadence(MODE_DAILY, times_per_day=timing["frequency"])
    return Cadence(MODE_INTERVAL, times_per_day=timing["frequency"], interval_days=days)


def _mark(
    user: User, events: Iterable[IntakeEvent], run: Mapping[str, Any], unit: str
) -> None:
    """Set the state the file gives, dated at noon (UTC) of the due day; null sets none."""
    if run["state"] is None:
        return
    amount = run.get("amount")
    marked = []
    for event in events:
        try:
            set_intake_state(
                event, user, run["state"], amount, unit if amount else None
            )
        except ValueError as exc:
            raise LoadError(f"an intake cannot be stored: {exc}") from exc
        event.state_set_at = datetime.combine(event.due_date, time(12), tzinfo=UTC)
        marked.append(event)
    IntakeEvent.objects.bulk_update(marked, ["state_set_at"], batch_size=BATCH)


def _vouch(events: list[IntakeEvent], block: Mapping[str, Any]) -> int:
    DemoProvenance.objects.bulk_create(
        [provenance_row(block, intake=event) for event in events], batch_size=BATCH
    )
    return len(events)

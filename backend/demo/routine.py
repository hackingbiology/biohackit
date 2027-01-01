# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The daily routine of a synthetic persona (x05 b3c2a): its products, its running protocol
and its intakes, written through the same services as the API.

Each intervention carries its typed schedule, counted from the start of the protocol, so
the site works out its due intakes on every day after the load too. An intervention may
instead have only a name and a free-text schedule: it is never due. An intake is stored only
where the file gives it a state. Only this loader dates a mark or the tracking in the past.
The shape of the file, its dates and its cross-references were checked by
tools/demo/check_dataset.py.
"""

from collections.abc import Iterable, Mapping
from datetime import date
from typing import Any

from django.utils import timezone
from rest_framework.exceptions import (  # type: ignore[import-untyped]  # DRF ships no stubs
    ValidationError as ServiceValidationError,
)

from accounts.models import User
from core.cadence import MODE_DAILY, MODE_INTERVAL, Cadence, due_events
from protocols import services as protocol_services
from protocols.intake import set_intake_state
from protocols.models import IntakeEvent, Protocol, ProtocolVersion
from substances.models import Product
from substances.products import add_ingredient, create_product
from substances.services import SubstanceError

from .declared_tests import declared_tests
from .load_common import (
    BATCH,
    LoadError,
    LoadSummary,
    Persona,
    Registry,
    noon,
    provenance_row,
    timing_wording,
    vouch,
)
from .models import intervention_hash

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
    _count_catalog_links(persona["protocol"]["interventions"], registry, summary)
    for run in persona["intakes"]:
        if run["state"] is not None:
            marks = _marks(user, version, persona["protocol"], run)
            summary.intakes += vouch("intake", marks, run["provenance"])


def _substance(name: str, registry: Registry) -> int:
    substance_id = registry.substance_named(name)
    if substance_id is None:
        raise LoadError(f"no substance is named '{name}'")
    return substance_id


def _count_catalog_links(
    items: Iterable[Mapping[str, Any]], registry: Registry, summary: LoadSummary
) -> None:
    for item in items:
        if "catalog_entry" in item:
            linked = item["catalog_entry"] in registry.ids_by_entry
            summary.catalog_links += linked
            summary.catalog_links_missing += not linked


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
    item: Mapping[str, Any],
    first_day: str,
    products: Mapping[str, Product],
    registry: Registry,
) -> dict[str, Any]:
    if "name" in item:  # only words: no product, dose or link
        return {"name": item["name"], "schedule": item["schedule"]}
    wording = timing_wording(item["timing"])
    if wording is None:
        raise LoadError(f"{item['substance_name']}: the timing is not in the list")
    # Without a live and linked entry the intervention is loaded without the link.
    linked = registry.ids_by_entry.get(item.get("catalog_entry", ""))
    return {
        "name": registry.names[_substance(item["substance_name"], registry)],
        "amount": item["dose"],
        "unit": item["ucum"],
        "schedule": wording,
        "product_id": products[item["product"]].pk,
        "units_per_day": item["units_per_day"],
        "cadence": _cadence(item["timing"]).to_dict(),
        "cadence_start": first_day,
        **({} if linked is None else {"substance_id": linked}),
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
                "interventions": [
                    _intervention(i, plan["in_effect_since"], products, registry)
                    for i in items
                ],
                "measures": declared_tests(plan),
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


def _marks(
    user: User,
    version: ProtocolVersion,
    plan: Mapping[str, Any],
    run: Mapping[str, Any],
) -> list[IntakeEvent]:
    """The due intakes of the run, marked with its state at noon (UTC) of their day."""
    index, amount = run["intervention"], run.get("amount")
    item = plan["interventions"][index]
    first, last = (date.fromisoformat(run[key]) for key in ("first_date", "last_date"))
    start = date.fromisoformat(plan["in_effect_since"])
    marks = []
    for day, occurrence in due_events(_cadence(item["timing"]), start, first, last):
        mark = IntakeEvent(
            owner=user,
            protocol_id=version.protocol_id,
            version=version,
            intervention_key=str(index),
            due_date=day,
            occurrence_index=occurrence,
        )
        try:
            set_intake_state(
                mark, user, run["state"], amount, item["ucum"] if amount else None
            )
        except ValueError as exc:
            raise LoadError(f"an intake cannot be stored: {exc}") from exc
        mark.state_set_at = noon(day)
        marks.append(mark)
    IntakeEvent.objects.bulk_update(marks, ["state_set_at"], batch_size=BATCH)
    return marks

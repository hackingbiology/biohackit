# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Intake events -> OMOP DRUG_EXPOSURE row and FHIR R4 MedicationAdministration (M04 TG-f).

Pure, no DB writes, no HTTP route. Only an event whose state the owner set explicitly
and which is `done` or `partial` is exported; no state is ever guessed. The date is the
event's own `due_date`. `quantity` is the amount the owner entered, only when its unit
equals the stored unit and the intervention is not per body weight; never the planned
dose, never converted. See docs/omop/drug-exposure-mapping.md (intake events).
"""

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from django.contrib.auth.models import AbstractBaseUser

from .facets import is_per_weight
from .models import IntakeEvent, IntakeState
from .omop import source_value_row

# Q151: only these two states give an administration; no `not-done` resource is written.
ADMINISTRATION_STATUS = {IntakeState.DONE: "completed", IntakeState.PARTIAL: "stopped"}


def _item(event: IntakeEvent) -> dict[str, Any]:
    return event.version.snapshot["interventions"][int(event.intervention_key)]


def is_exportable(event: IntakeEvent) -> bool:
    """Done or partial, set explicitly by the owner (never by a rule or another user)."""
    return (
        event.state in ADMINISTRATION_STATUS
        and event.state_set_by_id is not None
        and event.state_set_by_id == event.owner_id
    )


def _entered_quantity(event: IntakeEvent, item: dict[str, Any]) -> Decimal | None:
    unit = item["unit"] or None
    if event.entered_amount is None or unit is None or is_per_weight(item):
        return None
    return event.entered_amount if event.entered_unit == unit else None


def intake_event_to_omop_drug_exposure(event: IntakeEvent) -> dict[str, Any] | None:
    """The DRUG_EXPOSURE-shaped dict of one event, or None when it must not be exported."""
    if not is_exportable(event):
        return None
    item = _item(event)
    row = source_value_row(item)
    row["drug_exposure_start_date"] = event.due_date
    row["quantity"] = _entered_quantity(event, item)
    return row


def intake_event_to_fhir_administration(event: IntakeEvent) -> dict[str, Any] | None:
    """Hand-written R4 MedicationAdministration (no code, no URL, medication as text)."""
    if not is_exportable(event):
        return None
    item = _item(event)
    resource: dict[str, Any] = {
        "resourceType": "MedicationAdministration",
        "status": ADMINISTRATION_STATUS[IntakeState(event.state)],
        "medicationCodeableConcept": {"text": item["name"]},
        "effectiveDateTime": event.due_date.isoformat(),
    }
    quantity = _entered_quantity(event, item)
    if quantity is not None:
        # free-text stored unit: no system or code is attached (it is not validated as UCUM)
        resource["dosage"] = {"dose": {"value": quantity, "unit": item["unit"]}}
    return resource


def export_owner_intake_events(
    owner: AbstractBaseUser, events: Iterable[IntakeEvent]
) -> list[dict[str, Any]]:
    """Per exportable event of `owner`: its id, one DRUG_EXPOSURE row and one administration."""
    return [
        {
            "event_id": e.pk,
            "drug_exposure": intake_event_to_omop_drug_exposure(e),
            "administration": intake_event_to_fhir_administration(e),
        }
        for e in events
        if e.owner_id == owner.pk and is_exportable(e)
    ]

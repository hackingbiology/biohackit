# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Intake export by stored state (M04 TG-f). Synthetic values only."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from protocols import intake_export
from protocols.intake import set_intake_state
from protocols.intake_export import (
    export_owner_intake_events,
    intake_event_to_fhir_administration,
    intake_event_to_omop_drug_exposure,
)
from protocols.models import IntakeEvent, ProtocolVersion
from protocols.omop import DRUG_EXPOSURE_COLUMNS

START = date(2026, 1, 1)
DAILY = {"mode": "daily", "times_per_day": 1}


@pytest.fixture
def owner(db) -> User:
    return User.objects.create_user(email="o@example.com", password="correct-horse-9")


def _version(owner, **item):
    client = APIClient()
    client.force_authenticate(owner)
    base = {"name": "Synthetic", "amount": "5", "unit": "mg", "schedule": "daily"}
    base["cadence"] = DAILY
    body = {"title": "S", "level": "medical", "interventions": [{**base, **item}]}
    pid = client.post("/api/protocols/", body, format="json").json()["id"]
    r = client.patch(
        f"/api/protocols/{pid}/", {"state": "active", "reason": "go"}, format="json"
    )
    assert r.status_code == 200, r.content
    return ProtocolVersion.objects.get(protocol_id=pid, number=1)


def _events(version, days=1):
    """One intake on each day, as a row that is not stored and has no state."""
    return [
        IntakeEvent(
            owner=version.protocol.owner,
            protocol_id=version.protocol_id,
            version=version,
            intervention_key="0",
            due_date=START + timedelta(days=n),
            occurrence_index=1,
        )
        for n in range(days)
    ]


def _marked(owner, state, amount=None, entered_unit=None, **item):
    event = _events(_version(owner, **item))[0]
    return set_intake_state(event, owner, state, amount, entered_unit)


def test_done_exports_one_administration_and_one_exposure(owner) -> None:
    # scenario: daily-log-and-adherence::a-done-intake-exports-one-administration-and-one-exposure
    event = _marked(owner, "done")
    out = export_owner_intake_events(owner, [event])
    assert len(out) == 1
    row = out[0]["drug_exposure"]
    assert tuple(row) == DRUG_EXPOSURE_COLUMNS
    assert row["drug_exposure_start_date"] == event.due_date
    assert row["drug_source_value"] == "Synthetic"
    assert row["quantity"] is None
    admin = out[0]["administration"]
    assert admin["status"] == "completed"
    assert admin["resourceType"] == "MedicationAdministration"
    assert admin["medicationCodeableConcept"] == {"text": "Synthetic"}
    concept_columns = [c for c in DRUG_EXPOSURE_COLUMNS if c.endswith("concept_id")]
    assert all(row[c] is None for c in concept_columns)


@pytest.mark.parametrize("state", ["skipped", "missed"])
def test_skipped_or_missed_writes_no_exposure(owner, state) -> None:
    # scenario: daily-log-and-adherence::a-skipped-or-missed-intake-writes-no-exposure
    event = _marked(owner, state)
    assert intake_event_to_omop_drug_exposure(event) is None
    assert intake_event_to_fhir_administration(event) is None
    assert export_owner_intake_events(owner, [event]) == []


def test_each_event_is_dated_by_its_own_day(owner) -> None:
    # scenario: daily-log-and-adherence::each-event-is-dated-by-its-own-day
    events = _events(_version(owner), days=2)
    for e in events:
        set_intake_state(e, owner, "done")
    rows = [intake_event_to_omop_drug_exposure(e) for e in events]
    assert [r["drug_exposure_start_date"] for r in rows] == [
        date(2026, 1, 1),
        date(2026, 1, 2),
    ]


def test_partial_with_entered_amount_exports_it(owner) -> None:
    # scenario: daily-log-and-adherence::a-partial-intake-with-an-entered-amount-exports-that-amount
    event = _marked(owner, "partial", "2.5", "mg")
    row = intake_event_to_omop_drug_exposure(event)
    assert row["quantity"] == Decimal("2.5")
    assert row["dose_unit_source_value"] == "mg"
    admin = intake_event_to_fhir_administration(event)
    assert admin["status"] == "stopped"
    assert admin["dosage"]["dose"] == {"value": Decimal("2.5"), "unit": "mg"}


def test_partial_without_amount_has_empty_quantity(owner) -> None:
    # scenario: daily-log-and-adherence::a-partial-intake-without-an-entered-amount-exports-an-empty-quantity
    event = _marked(owner, "partial")
    assert intake_event_to_omop_drug_exposure(event)["quantity"] is None
    assert "dosage" not in intake_event_to_fhir_administration(event)


def test_state_set_by_a_rule_exports_nothing(owner) -> None:
    # scenario: daily-log-and-adherence::a-state-set-by-a-rule-exports-no-exposure
    other = User.objects.create_user(email="p@example.com", password="correct-horse-9")
    event = _events(_version(owner))[0]
    with pytest.raises(PermissionError):
        set_intake_state(event, other, "done")
    assert event.state is None
    assert not IntakeEvent.objects.exists()
    assert intake_event_to_omop_drug_exposure(event) is None
    assert export_owner_intake_events(owner, [event]) == []


def test_event_without_state_exports_nothing(owner) -> None:
    # scenario: daily-log-and-adherence::an-event-without-a-recorded-state-exports-nothing
    # Rows that an earlier version of the site stored without a mark.
    events = IntakeEvent.objects.bulk_create(_events(_version(owner), days=2))
    assert all(e.state is None for e in events)
    assert all(intake_event_to_omop_drug_exposure(e) is None for e in events)
    assert all(intake_event_to_fhir_administration(e) is None for e in events)
    assert export_owner_intake_events(owner, events) == []


def test_other_owner_events_are_not_exported(owner) -> None:
    event = _marked(owner, "done")
    other = User.objects.create_user(email="p@example.com", password="correct-horse-9")
    assert export_owner_intake_events(other, [event]) == []


def test_amount_in_a_different_unit_gives_empty_quantity(owner) -> None:
    # scenario: daily-log-and-adherence::an-entered-amount-in-a-different-unit-exports-an-empty-quantity
    for state in ("done", "partial"):
        event = _marked(owner, state, "2500", "ug")
        row = intake_event_to_omop_drug_exposure(event)
        assert row["quantity"] is None and row["dose_unit_source_value"] == "mg"
        assert "dosage" not in intake_event_to_fhir_administration(event)


def test_per_weight_amount_gives_empty_quantity(owner) -> None:
    # scenario: daily-log-and-adherence::an-entered-per-weight-amount-exports-an-empty-quantity
    event = _marked(
        owner,
        "done",
        "2",
        "mg/kg",
        unit="mg/kg",
        basis="per_body_weight",
        provenance="human-derived",
        provenance_source="Synthetic study X, table 2",
    )
    row = intake_event_to_omop_drug_exposure(event)
    assert row["quantity"] is None
    assert row["dose_unit_source_value"] == "mg/kg"


def test_only_intake_events_are_exported() -> None:
    # scenario: daily-log-and-adherence::other-logs-are-not-exported-by-this-change
    public = {
        n for n in dir(intake_export) if n.startswith(("export_", "intake_event_"))
    }
    assert public == {
        "export_owner_intake_events",
        "intake_event_to_fhir_administration",
        "intake_event_to_omop_drug_exposure",
    }

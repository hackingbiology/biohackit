# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only daily intake schedule and in-app reminders (M04 TG-e part 1). Synthetic values
only. What is due is computed from the declared schedules (test_due_intakes.py)."""

import sys
from datetime import date

import pytest
from django.core import mail
from rest_framework.test import APIClient

from accounts.models import User
from protocols.intake import set_intake_state
from protocols.models import IntakeEvent, Protocol, ProtocolVersion

DAY = date(2026, 1, 5)
URL = "/api/daily-log/intakes/"
DAILY = {"mode": "daily", "times_per_day": 1}


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _version(owner: User, interventions: list[dict], times: int = 1) -> ProtocolVersion:
    """A protocol in effect since DAY, with each intervention due `times` a day."""
    client = _client(owner)
    cadence = {**DAILY, "times_per_day": times}
    items = [{**item, "cadence": cadence} for item in interventions]
    body = {"title": "Synthetic", "level": "medical", "interventions": items}
    pid = client.post("/api/protocols/", body, format="json").json()["id"]
    r = client.patch(
        f"/api/protocols/{pid}/", {"state": "active", "reason": "go"}, format="json"
    )
    assert r.status_code == 200, r.content
    # Tracked since DAY, as the demo loader does; the services start a protocol today.
    Protocol.objects.filter(pk=pid).update(in_effect_since=DAY, tracked_since=DAY)
    return ProtocolVersion.objects.get(protocol_id=pid, number=1)


def _mark(version: ProtocolVersion, state: str) -> None:
    """The owner's mark of the first intervention on DAY."""
    event = IntakeEvent(
        owner_id=version.protocol.owner_id,
        protocol_id=version.protocol_id,
        version=version,
        intervention_key="0",
        due_date=DAY,
        occurrence_index=1,
    )
    set_intake_state(event, version.protocol.owner, state)


@pytest.fixture
def owner(db) -> User:
    return User.objects.create_user(email="o@example.com", password="correct-horse-9")


@pytest.fixture
def stranger(db) -> User:
    return User.objects.create_user(email="s@example.com", password="correct-horse-9")


def _get(user: User) -> dict:
    r = _client(user).get(URL, {"date": DAY.isoformat()})
    assert r.status_code == 200, r.content
    return r.json()


def test_pending_intake_becomes_in_app_reminder_only(owner) -> None:
    # scenario: daily-log-and-adherence::intake-reminder-appears-in-the-app
    version = _version(
        owner,
        [
            {"name": "alpha", "amount": "5", "unit": "mg", "schedule": "morning"},
            {"name": "beta", "amount": "2", "unit": "g", "schedule": "morning"},
        ],
    )
    _mark(version, "done")
    modules_before = set(sys.modules)
    data = _get(owner)
    rows = {r["intervention"]: r for g in data["groups"] for r in g["intakes"]}
    dose = rows["alpha"]["dose"]
    assert (dose["amount"], dose["unit"], dose["basis"]) == ("5", "mg", "absolute")
    assert rows["alpha"]["slot"] == "morning" and rows["alpha"]["state"] == "done"
    assert rows["beta"]["state"] is None
    assert [r["mark_url"] for r in data["reminders"]] == [rows["beta"]["mark_url"]]
    assert "beta" in data["reminders"][0]["message"]
    assert mail.outbox == []
    new = set(sys.modules) - modules_before
    assert not [m for m in new if "webpush" in m or "push" in m.split(".")]


def test_reading_never_changes_a_state(owner) -> None:
    version = _version(owner, [{"name": "alpha"}, {"name": "beta"}])
    _mark(version, "skipped")

    def snapshot():
        return list(
            IntakeEvent.objects.order_by("id").values_list(
                "id", "state", "state_set_by_id", "state_set_at"
            )
        )

    before = snapshot()
    assert len(before) == 1
    _get(owner)
    assert snapshot() == before


def test_130_intakes_grouped_deterministic_and_bounded_queries(
    owner, django_assert_max_num_queries
) -> None:
    # scenario: pills-management::130-pills-a-day-stays-manageable
    # scenario: pills-management::schedule-appears-where-the-user-acts
    slots = ["morning", "noon", "evening", ""]
    items = [
        {"name": f"item{n:02d}", "amount": "1", "unit": "mg", "schedule": slots[n % 4]}
        for n in range(13)
    ]
    _version(owner, items, times=10)
    client = _client(owner)
    with django_assert_max_num_queries(3):
        first = client.get(URL, {"date": DAY.isoformat()}).json()
    second = client.get(URL, {"date": DAY.isoformat()}).json()
    assert first == second
    assert [g["slot"] for g in first["groups"]] == ["evening", "morning", "noon", ""]
    assert sum(len(g["intakes"]) for g in first["groups"]) == 130
    assert len(first["reminders"]) == 130


def test_other_users_events_and_anonymous(owner, stranger) -> None:
    _version(owner, [{"name": "alpha"}])
    assert _get(stranger) == {
        "date": DAY.isoformat(),
        "groups": [],
        "reminders": [],
        "no_schedule": [],
        "has_schedule": False,
    }
    assert APIClient().get(URL, {"date": DAY.isoformat()}).status_code in (401, 403)
    assert _client(owner).get(URL, {"date": "nope"}).status_code == 400
    assert _client(owner).get(URL).status_code == 400


def test_dose_comes_only_from_the_snapshot(owner) -> None:
    _version(owner, [{"name": "plain"}])
    row = _get(owner)["groups"][0]["intakes"][0]
    assert row["dose"] == {
        "amount": "",
        "unit": "",
        "basis": "absolute",
        "provenance": "",
        "provenance_source": "",
    }
    assert row["slot"] == ""


def test_per_weight_dose_is_not_shown_as_absolute(owner) -> None:
    _version(
        owner,
        [
            {
                "name": "weighty",
                "amount": "5",
                "unit": "mg/kg",
                "basis": "per_body_weight",
                "provenance": "human-derived",
                "provenance_source": "Synthetic study X, table 2",
            }
        ],
    )
    dose = _get(owner)["groups"][0]["intakes"][0]["dose"]
    assert dose["basis"] == "per_body_weight"
    assert dose["absolute_dose"] is None
    assert dose["provenance"] == "human-derived"
    assert dose["provenance_source"] == "Synthetic study X, table 2"

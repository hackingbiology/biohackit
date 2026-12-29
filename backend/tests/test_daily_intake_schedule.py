# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only daily intake schedule and in-app reminders (M04 TG-e part 1). Synthetic values only."""

import sys
from datetime import date

import pytest
from django.core import mail
from rest_framework.test import APIClient

from accounts.models import User
from core.cadence import Cadence
from protocols.intake import generate_intake_events, set_intake_state
from protocols.models import IntakeEvent, ProtocolVersion

DAY = date(2026, 1, 5)
URL = "/api/daily-log/intakes/"


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _version(owner: User, interventions: list[dict]) -> ProtocolVersion:
    client = _client(owner)
    body = {"title": "Synthetic", "level": "medical", "interventions": interventions}
    pid = client.post("/api/protocols/", body, format="json").json()["id"]
    r = client.patch(
        f"/api/protocols/{pid}/", {"state": "active", "reason": "go"}, format="json"
    )
    assert r.status_code == 200, r.content
    return ProtocolVersion.objects.get(protocol_id=pid, number=1)


def _generate(version: ProtocolVersion, key: str, times: int = 1):
    return generate_intake_events(
        version, key, Cadence(mode="daily", times_per_day=times), DAY, DAY, DAY
    )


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
    done = _generate(version, "0")[0]
    pending = _generate(version, "1")[0]
    set_intake_state(done, owner, "done")
    modules_before = set(sys.modules)
    data = _get(owner)
    rows = {r["intervention"]: r for g in data["groups"] for r in g["intakes"]}
    dose = rows["alpha"]["dose"]
    assert (dose["amount"], dose["unit"], dose["basis"]) == ("5", "mg", "absolute")
    assert rows["alpha"]["slot"] == "morning" and rows["alpha"]["state"] == "done"
    assert rows["beta"]["state"] is None
    assert [r["event_id"] for r in data["reminders"]] == [pending.pk]
    assert "beta" in data["reminders"][0]["message"]
    assert mail.outbox == []
    new = set(sys.modules) - modules_before
    assert not [m for m in new if "webpush" in m or "push" in m.split(".")]


def test_reading_never_changes_a_state(owner) -> None:
    version = _version(owner, [{"name": "alpha"}, {"name": "beta"}])
    set_intake_state(_generate(version, "0")[0], owner, "skipped")
    _generate(version, "1")

    def snapshot():
        return list(
            IntakeEvent.objects.order_by("id").values_list(
                "id", "state", "state_set_by_id", "state_set_at"
            )
        )

    before = snapshot()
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
    version = _version(owner, items)
    for n in range(13):
        _generate(version, str(n), times=10)
    assert IntakeEvent.objects.count() == 130
    client = _client(owner)
    with django_assert_max_num_queries(3):
        first = client.get(URL, {"date": DAY.isoformat()}).json()
    second = client.get(URL, {"date": DAY.isoformat()}).json()
    assert first == second
    assert [g["slot"] for g in first["groups"]] == ["evening", "morning", "noon", ""]
    assert sum(len(g["intakes"]) for g in first["groups"]) == 130
    assert len(first["reminders"]) == 130


def test_other_users_events_and_anonymous(owner, stranger) -> None:
    _generate(_version(owner, [{"name": "alpha"}]), "0")
    assert _get(stranger) == {"date": DAY.isoformat(), "groups": [], "reminders": []}
    assert APIClient().get(URL, {"date": DAY.isoformat()}).status_code in (401, 403)
    assert _client(owner).get(URL, {"date": "nope"}).status_code == 400
    assert _client(owner).get(URL).status_code == 400


def test_dose_comes_only_from_the_snapshot(owner) -> None:
    version = _version(owner, [{"name": "plain"}])
    _generate(version, "0")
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
    version = _version(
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
    _generate(version, "0")
    dose = _get(owner)["groups"][0]["intakes"][0]["dose"]
    assert dose["basis"] == "per_body_weight"
    assert dose["absolute_dose"] is None
    assert dose["provenance"] == "human-derived"
    assert dose["provenance_source"] == "Synthetic study X, table 2"

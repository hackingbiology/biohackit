# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The Today list and marking one intake (x03 e1a). Every name and value is synthetic."""

from datetime import date

import pytest
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from core.cadence import Cadence
from protocols.models import IntakeEvent, Protocol, TherapySessionEvent
from protocols.therapy import (
    configure_therapy,
    create_therapy_type,
    generate_therapy_sessions,
)

DAY = date(2026, 1, 5)  # a Monday
TODAY = date(2026, 2, 1)  # frozen, so the fixed dates stay inside the session window
URL = "/api/daily-log/today/"
WEEKLY_MONDAY = {"mode": "days_of_week", "days_of_week": [1]}
EXERCISE = {
    "strength": True,
    "cardio": False,
    "mobility": False,
    "hiit": False,
    "strength_cadence": WEEKLY_MONDAY,
    "start_date": DAY.isoformat(),
}


@pytest.fixture(autouse=True)
def _frozen_today(monkeypatch) -> None:
    monkeypatch.setattr(timezone, "localdate", lambda: TODAY)


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def owner(db) -> User:
    return User.objects.create_user(email="o@example.com", password="correct-horse-9")


@pytest.fixture
def stranger(db) -> User:
    return User.objects.create_user(email="s@example.com", password="correct-horse-9")


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _intakes(user: User, names: list[str]) -> list[str]:
    """Daily intakes of a protocol in effect since DAY; the address of each on DAY."""
    client = _client(user)
    daily = {"mode": "daily", "times_per_day": 1}
    body = {
        "title": "Synthetic",
        "level": "medical",
        "interventions": [
            {"name": n, "schedule": "morning", "cadence": daily} for n in names
        ],
    }
    pid = client.post("/api/protocols/", body, format="json").json()["id"]
    client.patch(
        f"/api/protocols/{pid}/", {"state": "active", "reason": "go"}, format="json"
    )
    # Tracked since DAY, as the demo loader does; the services start a protocol today.
    Protocol.objects.filter(pk=pid).update(in_effect_since=DAY, tracked_since=DAY)
    return [
        f"/api/daily-log/intakes/{pid}/1/{i}/{DAY.isoformat()}/1/"
        for i in range(len(names))
    ]


def _stored(user: User) -> IntakeEvent:
    """One intake, already marked as skipped."""
    (url,) = _intakes(user, ["Alpha"])
    r = _client(user).put(url, {"state": "skipped"}, format="json")
    assert r.status_code == 200, r.content
    return IntakeEvent.objects.get(pk=r.json()["id"])


def _therapy(user: User) -> TherapySessionEvent:
    kind = create_therapy_type(user, "Synthetic therapy", [])
    therapy = configure_therapy(
        user, kind, Cadence(mode="daily", times_per_day=1), DAY, []
    )
    return generate_therapy_sessions(therapy, DAY, DAY)[0]


def _setup(user: User, names: list[str]) -> list[str]:
    addresses = _intakes(user, names)
    _therapy(user)
    assert (
        _client(user)
        .put("/api/protocols/exercise/profile/", EXERCISE, format="json")
        .status_code
        == 200
    )
    return addresses


def _today(user: User) -> list[dict]:
    r = _client(user).get(URL, {"date": DAY.isoformat()})
    assert r.status_code == 200, r.content
    assert r.json()["date"] == DAY.isoformat()
    return r.json()["items"]


def test_due_items_are_listed_and_marked_in_one_tap(owner, stranger) -> None:
    # scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
    first, second = _setup(owner, ["Alpha", "Beta"])
    _setup(stranger, ["Gamma"])

    items = _today(owner)
    assert [(i["kind"], i["name"]) for i in items] == [
        ("intake", "Alpha"),
        ("intake", "Beta"),
        ("therapy_session", "Synthetic therapy"),
        ("exercise_session", "strength"),
    ]
    assert all(i["state"] is None for i in items)
    assert items[0]["time"] == "morning"
    assert items[2]["time"] is None
    assert [i["mark_url"] for i in items[:2]] == [first, second]
    assert [i["mark_method"] for i in items] == ["PUT", "PUT", "POST", "PUT"]
    assert "Gamma" not in str(items)

    r = _client(owner).put(items[0]["mark_url"], {"state": "done"}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["state"] == "done"
    states = {i["name"]: i["state"] for i in _today(owner)}
    assert states == {
        "Alpha": "done",
        "Beta": None,
        "Synthetic therapy": None,
        "strength": None,
    }
    assert IntakeEvent.objects.get().intervention_key == "0"
    assert all(i["state"] is None for i in _today(stranger) if i["name"] != "Gamma")


def test_every_item_is_marked_with_its_own_method_and_address(owner) -> None:
    _setup(owner, ["Alpha"])
    client = _client(owner)
    for item in _today(owner):
        mark = getattr(client, item["mark_method"].lower())
        r = mark(item["mark_url"], {"state": "done"}, format="json")
        assert r.status_code == 200, r.content
    assert [i["state"] for i in _today(owner)] == ["done", "done", "done"]


# scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
def test_what_has_no_schedule_is_beside_the_items(owner) -> None:
    client = _client(owner)
    items = [{"name": "Alpha", "schedule": "some evenings"}]
    body = {"title": "Synthetic", "level": "medical", "interventions": items}
    pid = client.post("/api/protocols/", body, format="json").json()["id"]
    started = {"state": "active", "reason": "go"}
    assert client.patch(f"/api/protocols/{pid}/", started, format="json").json()
    Protocol.objects.filter(pk=pid).update(in_effect_since=DAY, tracked_since=DAY)
    assert client.get(URL, {"date": DAY.isoformat()}).json() == {
        "date": DAY.isoformat(),
        "items": [],
        "no_schedule": [
            {
                "protocol": pid,
                "protocol_title": "Synthetic",
                "intervention_key": "0",
                "intervention": "Alpha",
                "schedule": "some evenings",
            }
        ],
    }


def test_an_empty_day_lists_nothing(owner) -> None:
    assert _today(owner) == []


@pytest.mark.parametrize("params", [{}, {"date": "nope"}, {"date": "2026-13-01"}])
def test_a_missing_or_bad_date_is_refused(owner, params) -> None:
    assert _client(owner).get(URL, params).status_code == 400


def test_today_needs_a_signed_in_user(db) -> None:
    assert APIClient().get(URL, {"date": DAY.isoformat()}).status_code in (401, 403)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"state": "unknown"},
        {"state": "done", "unit": "mg"},
        {"state": "skipped", "amount": "1", "unit": "mg"},
        {"state": "done", "extra": 1},
    ],
)
def test_a_wrong_mark_is_refused_and_changes_nothing(owner, body) -> None:
    event = _stored(owner)
    r = _client(owner).post(
        f"/api/daily-log/intakes/{event.pk}/state/", body, format="json"
    )
    assert r.status_code == 400
    assert IntakeEvent.objects.get(pk=event.pk).state == "skipped"


def test_an_amount_with_a_unit_is_stored(owner) -> None:
    event = _stored(owner)
    r = _client(owner).post(
        f"/api/daily-log/intakes/{event.pk}/state/",
        {"state": "done", "amount": "2", "unit": "mg"},
        format="json",
    )
    assert r.status_code == 200
    assert (r.json()["amount"], r.json()["unit"]) == ("2", "mg")


def test_another_users_intake_is_a_404(owner, stranger) -> None:
    event = _stored(owner)
    r = _client(stranger).post(
        f"/api/daily-log/intakes/{event.pk}/state/", {"state": "done"}, format="json"
    )
    assert r.status_code == 404
    assert IntakeEvent.objects.get(pk=event.pk).state == "skipped"
    assert (
        _client(owner)
        .post("/api/daily-log/intakes/0/state/", {"state": "done"}, format="json")
        .status_code
        == 404
    )


def test_today_is_rate_limited(owner, monkeypatch) -> None:
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["daily_today"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "daily_today": "2/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(owner)
    codes = [client.get(URL, {"date": DAY.isoformat()}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_marking_is_rate_limited(owner, monkeypatch) -> None:
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["intake_state"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "intake_state": "2/min"}
    (url,) = _intakes(owner, ["Alpha"])
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(owner)
    marked = client.put(url, {"state": "done"}, format="json")
    assert marked.status_code == 200
    assert client.delete(url).status_code == 204
    assert client.put(url, {"state": "done"}, format="json").status_code == 429
    by_id = f"/api/daily-log/intakes/{marked.json()['id']}/state/"
    assert client.post(by_id, {"state": "done"}, format="json").status_code == 429
    assert not IntakeEvent.objects.exists()


def test_marking_is_post_only(owner) -> None:
    event = _stored(owner)
    assert (
        _client(owner).get(f"/api/daily-log/intakes/{event.pk}/state/").status_code
        == 405
    )

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Due therapy sessions in the daily log, with in-app reminders (M04 TG-e part 2).

Every therapy name, value, unit pairing and cadence below is fictitious test data, not a
recommendation.
"""

import sys
from datetime import date, timedelta

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from core.cadence import MAX_TIMES_PER_DAY, Cadence
from protocols.models import Therapy, TherapySessionEvent
from protocols.therapy import (
    MAX_PARAMETERS_PER_TYPE,
    configure_therapy,
    create_therapy_type,
    generate_therapy_sessions,
    set_session_state,
)
from protocols.therapy_schedule import MAX_RANGE_DAYS
from protocols.therapy_views import TherapySessionPagination

DAY = date(2026, 1, 5)  # a Monday
TODAY = date(2026, 2, 1)  # frozen, so the fixed dates stay inside the session window
URL = "/api/daily-log/therapy-sessions/"
STATES = ("done", "partial", "skipped", "missed")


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


def _therapy(owner: User, name: str, times: int = 1) -> Therapy:
    therapy_type = create_therapy_type(
        owner,
        name,
        [{"name": "duration", "unit": "min"}, {"name": "temperature", "unit": "Cel"}],
    )
    values = [{"parameter": "duration", "value": "20", "unit": "min"}]
    cadence = Cadence(mode="daily", times_per_day=times)
    return configure_therapy(owner, therapy_type, cadence, DAY, values)


def _sessions(therapy: Therapy, days: int = 1) -> list[TherapySessionEvent]:
    return generate_therapy_sessions(therapy, DAY, DAY + timedelta(days=days - 1))


def _get(user: User, **params: str) -> dict:
    r = _client(user).get(URL, params or {"date": DAY.isoformat()})
    assert r.status_code == 200, r.content
    return r.json()


def _stored() -> list[tuple]:
    return list(
        TherapySessionEvent.objects.order_by("id").values_list(
            "id", "state", "state_set_by_id", "state_set_at"
        )
    )


def test_stateless_due_session_is_listed_with_an_in_app_reminder_only(owner) -> None:
    # scenario: daily-log-and-adherence::due-session-appears-in-the-app
    # scenario: therapeutics-management::session-scheduled-and-reminded
    # The calendar clause of both scenarios is served by the from/to range of this same
    # read; there is no calendar model until M05 (Q163, Q377).
    therapy = _therapy(owner, "sauna")
    session = _sessions(therapy)[0]
    modules_before = set(sys.modules)
    data = _get(owner)
    assert data["sessions"] == [
        {
            "id": session.pk,
            "therapy": therapy.pk,
            "therapy_type": "sauna",
            "due_date": DAY.isoformat(),
            "occurrence_index": 1,
            "state": None,
        }
    ]
    assert data["therapies"] == {
        str(therapy.pk): {
            "therapy_type": "sauna",
            "values": [{"parameter": "duration", "value": "20", "unit": "min"}],
        }
    }
    assert data["reminders"] == [
        {
            "event_id": session.pk,
            "therapy_type": "sauna",
            "due_date": DAY.isoformat(),
            "message": "sauna session is due and not marked yet.",
        }
    ]
    assert mail.outbox == []
    new = set(sys.modules) - modules_before
    assert not [m for m in new if "webpush" in m or "push" in m.split(".")]


@pytest.mark.parametrize("state", STATES)
def test_a_session_with_a_state_gets_no_reminder(owner, state) -> None:
    # scenario: daily-log-and-adherence::due-session-appears-in-the-app
    session = _sessions(_therapy(owner, "sauna"))[0]
    set_session_state(session, owner, state)
    data = _get(owner)
    assert [s["state"] for s in data["sessions"]] == [state]
    assert data["reminders"] == []
    assert mail.outbox == []


def test_reading_creates_no_session_and_writes_no_state(owner) -> None:
    quiet = _therapy(owner, "cold plunge")  # configured, no session generated
    sessions = _sessions(_therapy(owner, "sauna"), days=2)
    set_session_state(sessions[0], owner, "skipped")
    before = _stored()
    day_two = (DAY + timedelta(days=1)).isoformat()
    _get(owner)
    data = _get(owner, **{"from": DAY.isoformat(), "to": day_two})
    assert _stored() == before
    assert not TherapySessionEvent.objects.filter(therapy=quiet).exists()
    assert {s["therapy_type"] for s in data["sessions"]} == {"sauna"}


def test_range_lists_each_day_in_a_stable_order(owner) -> None:
    # scenario: therapeutics-management::session-scheduled-and-reminded
    _sessions(_therapy(owner, "sauna", times=2), days=3)
    _sessions(_therapy(owner, "cold plunge"), days=3)
    last = DAY + timedelta(days=1)
    params = {"from": DAY.isoformat(), "to": last.isoformat()}
    first = _get(owner, **params)
    assert first == _get(owner, **params)
    assert (first["from"], first["to"]) == (DAY.isoformat(), last.isoformat())
    assert [
        (s["due_date"], s["therapy_type"], s["occurrence_index"])
        for s in first["sessions"]
    ] == [
        (day.isoformat(), name, index)
        for day in (DAY, last)
        for name, index in (("cold plunge", 1), ("sauna", 1), ("sauna", 2))
    ]
    assert len(first["reminders"]) == 6


def test_query_count_does_not_grow_with_the_sessions(
    owner, django_assert_max_num_queries
) -> None:
    for n in range(5):
        _sessions(_therapy(owner, f"therapy {n}", times=4), days=7)
    assert TherapySessionEvent.objects.count() == 140
    client = _client(owner)
    params = {
        "from": DAY.isoformat(),
        "to": (DAY + timedelta(days=6)).isoformat(),
        "page_size": "500",
    }
    with django_assert_max_num_queries(4):  # count, page, values, parameters
        data = client.get(URL, params).json()
    assert len(data["sessions"]) == 140
    with django_assert_max_num_queries(4):
        assert len(client.get(URL, {"date": DAY.isoformat()}).json()["sessions"]) == 20


def test_other_users_sessions_and_anonymous(owner, stranger) -> None:
    _sessions(_therapy(owner, "sauna"))
    day = DAY.isoformat()
    assert _get(stranger) == {
        "from": day,
        "to": day,
        "count": 0,
        "next": None,
        "previous": None,
        "sessions": [],
        "therapies": {},
        "reminders": [],
    }
    assert APIClient().get(URL, {"date": day}).status_code in (401, 403)
    assert _client(owner).post(URL, {"date": day}).status_code == 405


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"date": "nope"},
        {"from": DAY.isoformat()},
        {"to": DAY.isoformat()},
        {"from": "nope", "to": DAY.isoformat()},
        {"date": DAY.isoformat(), "from": DAY.isoformat(), "to": DAY.isoformat()},
        {"from": DAY.isoformat(), "to": (DAY - timedelta(days=1)).isoformat()},
        {
            "from": DAY.isoformat(),
            "to": (DAY + timedelta(days=MAX_RANGE_DAYS)).isoformat(),
        },
    ],
)
def test_invalid_date_or_range_is_refused(owner, params) -> None:
    assert _client(owner).get(URL, params).status_code == 400


def test_longest_range_is_accepted(owner) -> None:
    last = DAY + timedelta(days=MAX_RANGE_DAYS - 1)
    data = _get(owner, **{"from": DAY.isoformat(), "to": last.isoformat()})
    assert data["sessions"] == []


def test_pages_cover_every_session_once_with_their_own_reminders(owner) -> None:
    sessions = _sessions(_therapy(owner, "sauna", times=2), days=3)
    set_session_state(sessions[0], owner, "done")
    params = {
        "from": DAY.isoformat(),
        "to": (DAY + timedelta(days=2)).isoformat(),
        "page_size": "4",
    }
    one = _get(owner, **params)
    two = _get(owner, **params, page="2")
    assert (one["count"], two["count"]) == (6, 6)
    assert one["previous"] is None and two["next"] is None
    assert "page=2" in one["next"]
    ids = [s["id"] for s in one["sessions"] + two["sessions"]]
    assert (len(one["sessions"]), len(two["sessions"])) == (4, 2)
    assert sorted(ids) == sorted(s.pk for s in sessions)
    for page in (one, two):
        pending = [s["id"] for s in page["sessions"] if s["state"] is None]
        assert [r["event_id"] for r in page["reminders"]] == pending
        assert len(page["therapies"]) == 1
    assert _client(owner).get(URL, {**params, "page": "3"}).status_code == 404


def test_response_is_bounded_at_the_storage_caps(owner) -> None:
    """Most parameters, most sessions per day, longest range: one page, values once (Q376)."""
    parameters = [
        {"name": f"p{n}", "unit": "min"} for n in range(MAX_PARAMETERS_PER_TYPE)
    ]
    values = [{"parameter": p["name"], "value": "1", "unit": "min"} for p in parameters]
    cadence = Cadence(mode="daily", times_per_day=MAX_TIMES_PER_DAY)
    last = DAY + timedelta(days=MAX_RANGE_DAYS - 1)
    for name in ("a", "b"):
        therapy_type = create_therapy_type(owner, name, parameters)
        therapy = configure_therapy(owner, therapy_type, cadence, DAY, values)
        generate_therapy_sessions(therapy, DAY, last)
    total = 2 * MAX_TIMES_PER_DAY * MAX_RANGE_DAYS
    assert TherapySessionEvent.objects.count() == total
    span = {"from": DAY.isoformat(), "to": last.isoformat()}
    default = _get(owner, **span)
    assert default["count"] == total
    assert len(default["sessions"]) == TherapySessionPagination.page_size
    largest = _get(owner, **span, page_size="1000000")
    assert len(largest["sessions"]) == TherapySessionPagination.max_page_size
    assert len(largest["reminders"]) == TherapySessionPagination.max_page_size
    assert all("values" not in s for s in largest["sessions"])
    assert len(largest["therapies"]) == 2  # each therapy once, not once per session
    listed = sum(len(t["values"]) for t in largest["therapies"].values())
    assert listed == 2 * MAX_PARAMETERS_PER_TYPE


def test_read_is_rate_limited_per_user(owner, stranger, monkeypatch, settings) -> None:
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["daily_therapy_sessions"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "daily_therapy_sessions": "2/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(owner)
    day = {"date": DAY.isoformat()}
    assert [client.get(URL, day).status_code for _ in range(3)] == [200, 200, 429]
    assert _client(stranger).get(URL, day).status_code == 200

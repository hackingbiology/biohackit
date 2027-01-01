# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Intakes computed from the protocol versions, and their marks (M05 a4 part 1). Every name,
dose and schedule is invented. The clock is set by the tests, so that a protocol starts and
changes on known days."""

from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from protocols.models import IntakeEvent, ProtocolVersion

PROTOCOLS = "/api/protocols/"
INTAKES = "/api/daily-log/intakes/"
TODAY = "/api/daily-log/today/"
START = date(2026, 3, 2)  # a Monday
DAILY = {"mode": "daily", "times_per_day": 1}

Clock = Callable[[date], None]
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    def set_day(day: date) -> None:
        now = datetime.combine(day, time(12), tzinfo=UTC)
        monkeypatch.setattr(timezone, "now", lambda: now)

    set_day(START)
    return set_day


def client_of(email: str) -> APIClient:
    client = APIClient()
    client.force_authenticate(User.objects.create_user(email=email, password=None))
    return client


@pytest.fixture
def owner() -> APIClient:
    return client_of("o@example.com")


def item(name: str = "Substance A", **extra: Any) -> dict[str, Any]:
    return {"name": name, "amount": "1", "unit": "u-test", **extra}


def draft(client: APIClient, *items: dict[str, Any]) -> int:
    body = {"title": "Synthetic", "level": "medical", "interventions": items}
    made = client.post(PROTOCOLS, body, format="json")
    assert made.status_code == 201, made.content
    return int(made.json()["id"])


def change(client: APIClient, pk: int, **fields: Any) -> None:
    body = {"reason": "test", **fields}
    done = client.patch(f"{PROTOCOLS}{pk}/", body, format="json")
    assert done.status_code == 200, done.content


def started(client: APIClient, *items: dict[str, Any]) -> int:
    pk = draft(client, *items)
    change(client, pk, state="active")
    return pk


def listed(client: APIClient, day: date) -> list[dict[str, Any]]:
    """The intakes of the day; the Today list must hold the same ones in the same order."""
    asked = {"date": day.isoformat()}
    groups = client.get(INTAKES, asked).json()["groups"]
    rows = [row for group in groups for row in group["intakes"]]
    items = client.get(TODAY, asked).json()["items"]
    shared = ("id", "occurrence_index", "state", "mark_url")
    assert [[i[k] for k in shared] for i in items] == [
        [r[k] for k in shared] for r in rows
    ]
    assert {i["mark_method"] for i in items} <= {"PUT"}
    return rows


def days_due(client: APIClient, count: int = 14) -> list[int]:
    """How many days after START something is due, looking also at the days before."""
    return [n for n in range(-7, count) if listed(client, START + timedelta(days=n))]


def address(pk: int, day: date, version: int = 1, key: int = 0, nth: int = 1) -> str:
    return f"{INTAKES}{pk}/{version}/{key}/{day.isoformat()}/{nth}/"


def put(client: APIClient, url: str, state: str = "done", **extra: Any) -> Any:
    return client.put(url, {"state": state, **extra}, format="json")


# --- what is due ------------------------------------------------------------------------


# scenario: daily-log-and-adherence::one-tap-logging
@pytest.mark.parametrize(
    ("schedule", "expected"),
    [
        ({"cadence": DAILY}, list(range(14))),
        ({"cadence": {"mode": "days_of_week", "days_of_week": [1, 4]}}, [0, 3, 7, 10]),
        (
            {
                "cadence": {"mode": "interval", "interval_days": 3},
                "cadence_start": (START + timedelta(days=1)).isoformat(),
            },
            [1, 4, 7, 10, 13],
        ),
        (
            {
                "cadence": {"mode": "interval", "interval_days": 3},
                "cadence_start": (START - timedelta(days=1)).isoformat(),
            },
            [2, 5, 8, 11],
        ),
    ],
)
def test_a_started_protocol_fills_the_right_days_and_a_read_stores_nothing(
    owner: APIClient, schedule: dict[str, Any], expected: list[int]
) -> None:
    started(owner, item(schedule="morning", **schedule))
    assert IntakeEvent.objects.count() == 0
    assert days_due(owner) == expected
    row = listed(owner, START + timedelta(days=expected[0]))[0]
    assert (row["dose"]["amount"], row["dose"]["unit"]) == ("1", "u-test")
    assert (row["slot"], row["id"], row["state"]) == ("morning", None, None)
    assert IntakeEvent.objects.count() == 0


def test_each_time_of_the_day_is_one_intake(owner: APIClient) -> None:
    pk = started(owner, item(cadence={"mode": "daily", "times_per_day": 3}))
    assert [r["mark_url"] for r in listed(owner, START)] == [
        address(pk, START, nth=n) for n in (1, 2, 3)
    ]


def test_free_text_and_only_when_needed_are_never_due(owner: APIClient) -> None:
    started(owner, item(schedule="every day"), item("Substance B", as_needed=True))
    assert days_due(owner) == []


# scenario: daily-log-and-adherence::due-intakes-follow-the-version-in-effect
# scenario: daily-log-and-adherence::an-interval-keeps-its-days-after-a-dose-change
def test_a_dose_change_keeps_the_days_and_the_dose_of_the_earlier_ones(
    owner: APIClient, clock: Clock
) -> None:
    every_second = {
        "cadence": {"mode": "interval", "interval_days": 2},
        "cadence_start": START.isoformat(),
    }
    pk = started(owner, item(**every_second))
    clock(START + timedelta(days=5))  # a day on which nothing is due
    change(owner, pk, interventions=[{**item(**every_second), "amount": "2"}])
    assert days_due(owner, 10) == [0, 2, 4, 6, 8]
    doses = [
        listed(owner, START + timedelta(days=n))[0]["dose"]["amount"]
        for n in (0, 2, 4, 6, 8)
    ]
    assert doses == ["1", "1", "1", "2", "2"]


# scenario: daily-log-and-adherence::nothing-is-due-while-the-protocol-is-not-active
def test_nothing_is_due_in_draft_while_paused_or_after_the_end(
    owner: APIClient, clock: Clock
) -> None:
    draft(owner, item("Draft", cadence=DAILY))
    assert days_due(owner) == []
    pk = started(owner, item(cadence=DAILY))
    for day, state in ((3, "paused"), (5, "active"), (8, "completed")):
        clock(START + timedelta(days=day))
        change(owner, pk, state=state)
    assert days_due(owner) == [0, 1, 2, 5, 6, 7]


# scenario: daily-log-and-adherence::same-day-same-list
def test_a_past_day_reads_the_same_at_any_time_and_after_a_mark(
    owner: APIClient, clock: Clock
) -> None:
    started(
        owner,
        item("Substance B", schedule="noon", cadence={**DAILY, "times_per_day": 2}),
        item("Substance A", cadence=DAILY),
        item("Substance A", schedule="noon", cadence=DAILY),
    )
    started(owner, item("Substance A", schedule="noon", cadence=DAILY))
    first = listed(owner, START)
    assert len(first) == 5
    clock(START + timedelta(days=90))  # nobody opened the site in between
    assert listed(owner, START) == first
    assert put(owner, first[2]["mark_url"]).status_code == 200
    again = listed(owner, START)
    assert [r["mark_url"] for r in again] == [r["mark_url"] for r in first]
    assert [r["state"] for r in again] == [None, None, "done", None, None]


def test_the_number_of_queries_does_not_grow(
    owner: APIClient, django_assert_num_queries: Any
) -> None:
    started(owner, item(cadence=DAILY))
    asked = {"date": START.isoformat()}
    with django_assert_num_queries(3):
        owner.get(INTAKES, asked)
    ten = {"mode": "daily", "times_per_day": 10}
    for n in range(12):
        started(owner, item(f"Substance {n}", cadence=ten))
    started(owner, item("Substance nine", cadence={**ten, "times_per_day": 9}))
    rows = listed(owner, START)
    assert len(rows) == 130
    for row in rows[:20]:
        assert put(owner, row["mark_url"]).status_code == 200
    with django_assert_num_queries(3):
        body = owner.get(INTAKES, asked).json()
    assert len(body["reminders"]) == 110


# --- marks --------------------------------------------------------------------------------


# scenario: daily-log-and-adherence::first-mark-stores-the-event
def test_the_first_mark_stores_one_row_and_the_second_changes_it(
    owner: APIClient,
) -> None:
    pk = started(owner, item(cadence=DAILY))
    url = address(pk, START)
    first = put(owner, url, "partial", amount="0.5", unit="u-test")
    assert first.status_code == 200, first.content
    stored = IntakeEvent.objects.get()
    assert first.json()["id"] == stored.pk
    assert (stored.state, stored.state_set_by) == ("partial", stored.owner)
    assert stored.state_set_at == timezone.now()
    assert put(owner, url, "skipped").json() == {
        "id": stored.pk,
        "state": "skipped",
        "amount": None,
        "unit": "",
    }
    assert IntakeEvent.objects.get().state == "skipped"
    row = listed(owner, START)[0]
    assert (row["id"], row["state"]) == (stored.pk, "skipped")


# scenario: daily-log-and-adherence::clearing-a-mark-makes-the-intake-pending-again
def test_a_cleared_intake_has_no_state_in_both_lists(owner: APIClient) -> None:
    pk = started(owner, item(cadence=DAILY))
    url = address(pk, START)
    assert put(owner, url).status_code == 200
    for _ in range(2):  # clearing what is not marked changes nothing
        assert owner.delete(url).status_code == 204
        row = listed(owner, START)[0]
        assert (row["id"], row["state"]) == (None, None)
        assert IntakeEvent.objects.count() == 0
    reminders = owner.get(INTAKES, {"date": START.isoformat()}).json()["reminders"]
    assert [r["mark_url"] for r in reminders] == [url]


# scenario: daily-log-and-adherence::an-intake-that-is-not-due-cannot-be-marked
def test_an_intake_that_is_not_listed_cannot_be_marked_or_cleared(
    owner: APIClient, clock: Clock
) -> None:
    mondays = {"mode": "days_of_week", "days_of_week": [1]}
    pk = started(owner, item(cadence=mondays), item("Free text", schedule="daily"))
    clock(START + timedelta(days=8))
    other = client_of("p@example.com")
    refused = [
        (owner, address(pk, START + timedelta(days=1))),
        (owner, address(pk, START - timedelta(days=7))),  # before the protocol began
        (owner, address(pk, START, version=2)),
        (owner, address(pk, START, key=1)),
        (owner, address(pk, START, key=9)),
        (owner, address(pk, START, nth=2)),
        (owner, address(pk, START, nth=10**30)),
        (owner, address(pk + 1, START)),
        (other, address(pk, START)),
    ]
    for client, url in refused:
        assert put(client, url).status_code == 404, url
        assert client.delete(url).status_code == 404, url
    assert IntakeEvent.objects.count() == 0
    assert put(owner, address(pk, START)).status_code == 200


# scenario: daily-log-and-adherence::an-intake-that-is-not-due-cannot-be-marked
def test_a_day_out_of_bounds_cannot_be_marked_or_cleared(
    owner: APIClient, clock: Clock
) -> None:
    pk = started(owner, item(cadence=DAILY))
    now = START + timedelta(days=400)
    clock(now)
    for days, message in (
        (-367, "a day can be logged up to 366 days back"),
        (2, "a day that has not come yet"),
    ):
        url = address(pk, now + timedelta(days=days))
        assert listed(owner, now + timedelta(days=days)), "due, but out of bounds"
        for response in (put(owner, url), owner.delete(url)):
            assert response.status_code == 400
            assert response.json()["detail"].startswith(message)
    assert owner.delete(f"{INTAKES}{pk}/1/0/nope/1/").json().keys() == {"date"}
    assert IntakeEvent.objects.count() == 0
    for days in (-366, 0, 1):
        assert put(owner, address(pk, now + timedelta(days=days))).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"state": "taken"},
        {"state": "done", "amount": "1"},
        {"state": "done", "x": 1},
    ],
)
def test_a_wrong_mark_is_refused_and_stores_nothing(
    owner: APIClient, body: dict[str, Any]
) -> None:
    pk = started(owner, item(cadence=DAILY))
    response = owner.put(address(pk, START), body, format="json")
    assert response.status_code == 400
    assert IntakeEvent.objects.count() == 0


def test_a_stored_row_without_a_state_is_ignored_and_used_by_the_mark(
    owner: APIClient,
) -> None:
    pk = started(owner, item(cadence=DAILY))
    version = ProtocolVersion.objects.get()

    def row_without_state(day: date) -> IntakeEvent:
        return IntakeEvent.objects.create(
            owner=version.actor,
            protocol_id=pk,
            version=version,
            intervention_key="0",
            due_date=day,
            occurrence_index=1,
        )

    stored = row_without_state(START)
    row_without_state(START - timedelta(days=1))  # not due: not listed either
    assert listed(owner, START)[0]["id"] is None
    assert listed(owner, START - timedelta(days=1)) == []
    assert put(owner, address(pk, START)).json()["id"] == stored.pk
    assert IntakeEvent.objects.filter(due_date=START).count() == 1


def test_a_mark_stays_listed_with_its_own_dose_when_the_plan_changes_that_day(
    owner: APIClient,
) -> None:
    """The behaviour until a5 (Q3773): the mark is never dropped, and the new dose is
    asked too."""
    pk = started(owner, item(cadence=DAILY))
    assert put(owner, address(pk, START)).status_code == 200
    change(owner, pk, interventions=[{**item(cadence=DAILY), "amount": "2"}])

    def shown() -> list[tuple[str, str | None]]:
        return [(r["dose"]["amount"], r["state"]) for r in listed(owner, START)]

    assert shown() == [("1", "done"), ("2", None)]
    change(owner, pk, state="paused")
    assert shown() == [("1", "done")]
    assert put(owner, address(pk, START), "missed").status_code == 200
    assert shown() == [("1", "missed")]
    assert owner.delete(address(pk, START)).status_code == 204
    assert shown() == []

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Intakes computed from the protocol versions, and their marks (M05 a4, a5). Every name,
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
from protocols.intake_export import export_owner_intake_events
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


def row_without_state(version: ProtocolVersion, day: date) -> IntakeEvent:
    """A row as an earlier version of the site stored it."""
    return IntakeEvent.objects.create(
        owner=version.actor,
        protocol_id=version.protocol_id,
        version=version,
        intervention_key="0",
        due_date=day,
        occurrence_index=1,
    )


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


# --- what has no schedule -----------------------------------------------------------------


def unscheduled(client: APIClient, day: date = START) -> list[tuple[Any, ...]]:
    """Protocol, position, name and free text of what the day names without a schedule;
    both routes must give the same list, in the same order."""
    asked = {"date": day.isoformat()}
    rows = client.get(INTAKES, asked).json()["no_schedule"]
    assert client.get(TODAY, asked).json()["no_schedule"] == rows
    return [
        (r["protocol"], r["intervention_key"], r["intervention"], r["schedule"])
        for r in rows
    ]


def any_schedule(client: APIClient, day: date = START) -> bool:
    return bool(client.get(INTAKES, {"date": day.isoformat()}).json()["has_schedule"])


# scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
def test_what_has_no_schedule_is_named_and_is_never_due_reminded_or_marked(
    owner: APIClient,
) -> None:
    pk = started(
        owner,
        item(cadence=DAILY),
        item("Substance B", schedule="some evenings"),
        item("Substance C", as_needed=True),
        item("Substance D"),
    )
    assert unscheduled(owner) == [
        (pk, "1", "Substance B", "some evenings"),
        (pk, "3", "Substance D", ""),
    ]
    assert [r["intervention"] for r in listed(owner, START)] == ["Substance A"]
    body = owner.get(INTAKES, {"date": START.isoformat()}).json()
    assert [r["intervention"] for r in body["reminders"]] == ["Substance A"]
    assert {r["protocol_title"] for r in body["no_schedule"]} == {"Synthetic"}
    for key in (1, 2, 3):
        assert put(owner, address(pk, START, key=key)).status_code == 404
    assert IntakeEvent.objects.count() == 0


# scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
def test_it_is_named_only_on_the_active_days_of_the_protocol(
    owner: APIClient, clock: Clock
) -> None:
    draft(owner, item("Draft", schedule="some evenings"))
    assert unscheduled(owner) == []
    pk = started(owner, item(schedule="some evenings"))
    for day, state in ((3, "paused"), (5, "active"), (8, "completed")):
        clock(START + timedelta(days=day))
        change(owner, pk, state=state)
    named = [n for n in range(-7, 14) if unscheduled(owner, START + timedelta(days=n))]
    assert named == [0, 1, 2, 5, 6, 7]


def test_a_schedule_added_later_ends_the_notice_from_that_day(
    owner: APIClient, clock: Clock
) -> None:
    pk = started(owner, item(schedule="some evenings"))
    clock(START + timedelta(days=2))
    change(owner, pk, interventions=[item(schedule="some evenings", cadence=DAILY)])
    days = [START + timedelta(days=n) for n in range(4)]
    assert [len(unscheduled(owner, day)) for day in days] == [1, 1, 0, 0]
    assert [len(listed(owner, day)) for day in days] == [0, 0, 1, 1]
    assert [any_schedule(owner, day) for day in days] == [False, False, True, True]


def test_two_protocols_are_named_in_a_stable_order(owner: APIClient) -> None:
    first = started(owner, item("Substance B"), item("Substance A"))
    second = started(owner, item("Substance A"))
    expected = [
        (first, "0", "Substance B", ""),
        (first, "1", "Substance A", ""),
        (second, "0", "Substance A", ""),
    ]
    assert unscheduled(owner) == expected
    change(owner, first, goals=["Changed"])
    assert unscheduled(owner) == expected


def test_another_person_never_sees_what_has_no_schedule(owner: APIClient) -> None:
    started(owner, item())
    other = client_of("p@example.com")
    assert (unscheduled(other), any_schedule(other)) == ([], False)


def test_a_schedule_counts_also_on_a_day_without_intakes(owner: APIClient) -> None:
    assert any_schedule(owner) is False
    started(owner, item(as_needed=True), item("Substance B"))
    assert any_schedule(owner) is False
    tuesdays = {"mode": "days_of_week", "days_of_week": [2]}
    pk = started(owner, item(cadence=tuesdays))
    assert listed(owner, START) == []
    assert any_schedule(owner) is True
    change(owner, pk, state="paused")
    assert any_schedule(owner) is False


def test_naming_many_items_adds_no_query(
    owner: APIClient, django_assert_num_queries: Any
) -> None:
    for _ in range(5):
        started(owner, *(item(f"Substance {n}") for n in range(20)))
    asked = {"date": START.isoformat()}
    with django_assert_num_queries(3):
        body = owner.get(INTAKES, asked).json()
    assert len(body["no_schedule"]) == 100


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

    stored = row_without_state(version, START)
    row_without_state(version, START - timedelta(days=1))  # not due: not listed either
    assert listed(owner, START)[0]["id"] is None
    assert listed(owner, START - timedelta(days=1)) == []
    assert put(owner, address(pk, START)).json()["id"] == stored.pk
    assert IntakeEvent.objects.filter(due_date=START).count() == 1


# --- a plan that changes during the day (a5) --------------------------------------------


def dosed(amount: str, name: str = "Substance A", **extra: Any) -> dict[str, Any]:
    return {**item(name, cadence=DAILY, **extra), "amount": amount}


def shown(client: APIClient, day: date = START) -> list[tuple[Any, ...]]:
    """Name, dose, state and "marked before the change" of each intake, by name and dose."""
    return sorted(
        (
            r["intervention"],
            r["dose"]["amount"],
            r["state"],
            r["marked_before_change"],
        )
        for r in listed(client, day)
    )


def mark_url_of(client: APIClient, name: str, amount: str) -> str:
    (url,) = [
        r["mark_url"]
        for r in listed(client, START)
        if (r["intervention"], r["dose"]["amount"]) == (name, amount)
    ]
    return str(url)


def refused_twice(client: APIClient, url: str, existing: str) -> None:
    """A second mark at `url` is a 409 that names the existing one and stores nothing."""
    before = list(IntakeEvent.objects.order_by("pk").values())
    answer = put(client, url, "skipped")
    assert answer.status_code == 409, answer.content
    assert answer.json()["mark_url"] == existing
    assert list(IntakeEvent.objects.order_by("pk").values()) == before


# scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
def test_a_marked_intake_is_shown_once_with_its_dose_after_a_dose_change(
    owner: APIClient, clock: Clock
) -> None:
    pk = started(owner, dosed("1"))
    first, second = address(pk, START), address(pk, START, version=2)
    assert put(owner, first).status_code == 200
    change(owner, pk, interventions=[dosed("2")])
    assert shown(owner) == [("Substance A", "1", "done", False)]
    assert [r["mark_url"] for r in listed(owner, START)] == [first]
    body = owner.get(INTAKES, {"date": START.isoformat()}).json()
    assert body["reminders"] == []
    refused_twice(owner, second, first)
    exported = export_owner_intake_events(
        User.objects.get(), IntakeEvent.objects.filter(due_date=START)
    )
    assert len(exported) == 1
    assert exported[0]["drug_exposure"]["drug_exposure_start_date"] == START
    # The next day asks the new dose.
    assert shown(owner, START + timedelta(days=1)) == [
        ("Substance A", "2", None, False)
    ]


def test_a_carried_mark_is_changed_and_cleared_at_its_own_address(
    owner: APIClient,
) -> None:
    pk = started(owner, dosed("1"))
    first, second = address(pk, START), address(pk, START, version=2)
    put(owner, first)
    change(owner, pk, interventions=[dosed("2")])
    assert put(owner, first, "missed").status_code == 200
    assert shown(owner) == [("Substance A", "1", "missed", False)]
    assert owner.delete(second).status_code == 404  # its mark is at the other address
    assert IntakeEvent.objects.count() == 1
    assert owner.delete(first).status_code == 204
    assert shown(owner) == [("Substance A", "2", None, False)]
    assert put(owner, first).status_code == 404
    assert put(owner, second).status_code == 200
    assert shown(owner) == [("Substance A", "2", "done", False)]


def test_a_list_read_before_the_change_cannot_mark_a_second_time(
    owner: APIClient, clock: Clock
) -> None:
    pk = started(owner, dosed("1"))
    clock(START + timedelta(days=1))
    change(owner, pk, interventions=[dosed("2")])
    day = START + timedelta(days=1)
    old, new = address(pk, day), address(pk, day, version=2)
    assert put(owner, old).status_code == 404  # replaced, and nothing is marked
    assert put(owner, new).status_code == 200
    refused_twice(owner, old, new)
    clock(START + timedelta(days=2))  # version 1 was never in effect on this day
    later = START + timedelta(days=2)
    assert put(owner, address(pk, later, version=2)).status_code == 200
    assert put(owner, address(pk, later)).status_code == 404


def test_a_mark_for_tomorrow_follows_a_change_made_today(owner: APIClient) -> None:
    tomorrow = START + timedelta(days=1)
    pk = started(owner, dosed("1"))
    assert put(owner, address(pk, tomorrow)).status_code == 200
    change(owner, pk, interventions=[dosed("2")])
    assert shown(owner, tomorrow) == [("Substance A", "1", "done", False)]
    refused_twice(owner, address(pk, tomorrow, version=2), address(pk, tomorrow))


# scenario: daily-log-and-adherence::a-pause-keeps-the-marks-of-the-day
def test_a_pause_keeps_the_three_marks_and_nothing_else_is_due(
    owner: APIClient,
) -> None:
    names = ["Substance A", "Substance B", "Substance C", "Substance D"]
    pk = started(owner, *(dosed("1", name) for name in names))
    for key in range(3):
        assert put(owner, address(pk, START, key=key)).status_code == 200
    change(owner, pk, state="paused")
    marks = [(name, "1", "done", True) for name in names[:3]]
    assert shown(owner) == marks
    body = owner.get(INTAKES, {"date": START.isoformat()}).json()
    assert body["reminders"] == []
    assert put(owner, address(pk, START, key=3)).status_code == 404
    assert put(owner, address(pk, START), "partial").status_code == 200
    assert shown(owner)[0] == ("Substance A", "1", "partial", True)
    # Resumed on the same day: the marks answer the intakes again.
    change(owner, pk, state="active")
    assert [row[2:] for row in shown(owner)] == [
        ("partial", False),
        ("done", False),
        ("done", False),
        (None, False),
    ]


def test_a_renamed_intervention_is_asked_and_its_mark_is_listed_apart(
    owner: APIClient,
) -> None:
    pk = started(owner, dosed("1"))
    put(owner, address(pk, START))
    change(owner, pk, interventions=[dosed("1", "  substance a ")])
    assert [row[2:] for row in shown(owner)] == [("done", False)]  # the same name
    change(owner, pk, interventions=[dosed("1", "Substance B")])
    assert shown(owner) == [
        ("Substance A", "1", "done", True),
        ("Substance B", "1", None, False),
    ]
    assert put(owner, address(pk, START, version=3)).status_code == 200


def test_a_removed_item_keeps_its_mark_and_a_moved_one_is_not_asked_again(
    owner: APIClient,
) -> None:
    a, b, c = (dosed("1", f"Substance {n}") for n in "ABC")
    pk = started(owner, a, b, c)
    put(owner, address(pk, START, key=0))
    put(owner, address(pk, START, key=1))
    change(owner, pk, interventions=[c, a])
    assert shown(owner) == [
        ("Substance A", "1", "done", False),
        ("Substance B", "1", "done", True),
        ("Substance C", "1", None, False),
    ]
    refused_twice(
        owner, address(pk, START, version=2, key=1), address(pk, START, key=0)
    )


def test_two_items_with_one_name_are_matched_in_their_order(owner: APIClient) -> None:
    pk = started(owner, dosed("1"), dosed("5", "Substance B"), dosed("2"))
    second = address(pk, START, key=2)
    assert put(owner, second).status_code == 200
    change(owner, pk, interventions=[dosed("3"), dosed("4")])
    assert shown(owner) == [
        ("Substance A", "2", "done", False),
        ("Substance A", "3", None, False),
    ]
    refused_twice(owner, address(pk, START, version=2, key=1), second)
    assert put(owner, address(pk, START, version=2, key=0)).status_code == 200


def test_each_time_of_the_day_is_matched_by_itself(owner: APIClient) -> None:
    def times(amount: str, count: int) -> dict[str, Any]:
        return {**dosed(amount), "cadence": {**DAILY, "times_per_day": count}}

    pk = started(owner, times("1", 3))
    for nth in (1, 3):
        put(owner, address(pk, START, nth=nth))
    change(owner, pk, interventions=[times("2", 2)])
    assert shown(owner) == [
        ("Substance A", "1", "done", False),
        ("Substance A", "1", "done", True),  # the third time is no longer planned
        ("Substance A", "2", None, False),
    ]
    assert mark_url_of(owner, "Substance A", "2") == address(
        pk, START, version=2, nth=2
    )
    refused_twice(owner, address(pk, START, version=2), address(pk, START))


def test_a_mark_of_one_protocol_never_answers_another_one(owner: APIClient) -> None:
    first, second = started(owner, dosed("1")), started(owner, dosed("1"))
    put(owner, address(first, START))
    change(owner, second, interventions=[dosed("2")])
    assert shown(owner) == [
        ("Substance A", "1", "done", False),
        ("Substance A", "2", None, False),
    ]
    assert put(owner, address(second, START, version=2)).status_code == 200


def test_two_changes_in_one_day_keep_one_mark(owner: APIClient) -> None:
    pk = started(owner, dosed("1"))
    put(owner, address(pk, START))
    change(owner, pk, interventions=[dosed("2")])
    change(owner, pk, interventions=[dosed("3")])
    assert shown(owner) == [("Substance A", "1", "done", False)]
    for version in (2, 3):
        refused_twice(owner, address(pk, START, version=version), address(pk, START))


def test_two_marks_stored_before_this_rule_both_stay_listed(owner: APIClient) -> None:
    pk = started(owner, dosed("1"))
    put(owner, address(pk, START))
    change(owner, pk, interventions=[dosed("2")])
    version = ProtocolVersion.objects.get(number=2)
    IntakeEvent.objects.create(
        owner=version.actor,
        protocol_id=pk,
        version=version,
        intervention_key="0",
        due_date=START,
        occurrence_index=1,
        state="done",
        state_set_by=version.actor,
        state_set_at=timezone.now(),
    )
    assert shown(owner) == [
        ("Substance A", "1", "done", True),
        ("Substance A", "2", "done", False),
    ]


# scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
def test_a_row_without_a_state_cannot_get_a_first_mark_by_its_id(
    owner: APIClient,
) -> None:
    pk = started(owner, dosed("1"))
    version = ProtocolVersion.objects.get(protocol_id=pk, number=1)
    row = row_without_state(version, START)
    change(owner, pk, interventions=[dosed("2")])
    marked = put(owner, address(pk, START, version=2))
    assert marked.status_code == 200
    before = list(IntakeEvent.objects.order_by("pk").values())
    assert len(before) == 2
    answer = owner.post(f"{INTAKES}{row.pk}/state/", {"state": "done"}, format="json")
    assert answer.status_code == 404, answer.content
    assert list(IntakeEvent.objects.order_by("pk").values()) == before
    assert shown(owner) == [("Substance A", "2", "done", False)]
    exported = export_owner_intake_events(
        User.objects.get(), IntakeEvent.objects.filter(due_date=START)
    )
    assert len(exported) == 1
    # A mark that is stored is still changed by its id.
    by_id = f"{INTAKES}{marked.json()['id']}/state/"
    assert owner.post(by_id, {"state": "missed"}, format="json").status_code == 200
    assert shown(owner) == [("Substance A", "2", "missed", False)]


def test_another_person_learns_nothing_of_a_mark(owner: APIClient) -> None:
    pk = started(owner, dosed("1"))
    put(owner, address(pk, START))
    change(owner, pk, interventions=[dosed("2")])
    other = client_of("p@example.com")
    for version in (1, 2):
        answer = put(other, address(pk, START, version=version))
        assert answer.status_code == 404
        assert "mark_url" not in answer.json()
    assert shown(other) == []


def test_the_number_of_queries_does_not_grow_with_the_versions_of_the_day(
    owner: APIClient, django_assert_num_queries: Any
) -> None:
    names = [f"Substance {n}" for n in range(5)]
    for _ in range(3):
        pk = started(owner, *(dosed("1", name) for name in names))
        for key, amount in enumerate(("2", "3", "4")):
            mark = put(owner, address(pk, START, version=key + 1, key=key))
            assert mark.status_code == 200
            change(owner, pk, interventions=[dosed(amount, name) for name in names])
    with django_assert_num_queries(3):
        body = owner.get(INTAKES, {"date": START.isoformat()}).json()
    rows = [row for group in body["groups"] for row in group["intakes"]]
    assert len(rows) == 15
    assert len(body["reminders"]) == 6

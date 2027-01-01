# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""One action marks the intakes of a time of day, and one undo clears them (M05 a12).
Every name, dose and schedule is invented. The clock is set by the tests."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from protocols.daily_log_views import MAX_GROUP
from protocols.models import IntakeEvent, ProtocolVersion
from tests.test_due_intakes import (
    DAILY,
    INTAKES,
    START,
    TODAY,
    address,
    change,
    client_of,
    dosed,
    item,
    listed,
    put,
    row_without_state,
    started,
)

BULK = f"{INTAKES}bulk/"
DATASET = Path(django_settings.BASE_DIR).parent / "data" / "demo" / "personas.json"
NOON = datetime.combine(START, datetime.min.time(), tzinfo=UTC) + timedelta(hours=12)

At = Callable[[timedelta], None]
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def at(monkeypatch: pytest.MonkeyPatch) -> At:
    """Sets the clock to a time after noon of START."""

    def set_clock(after: timedelta) -> None:
        now = NOON + after
        monkeypatch.setattr(timezone, "now", lambda: now)

    set_clock(timedelta())
    return set_clock


@pytest.fixture
def owner() -> APIClient:
    return client_of("o@example.com")


def one(protocol: int, key: int = 0, version: int = 1, nth: int = 1) -> dict[str, int]:
    return {"protocol": protocol, "version": version, "key": key, "occurrence": nth}


def mark(client: APIClient, items: Any, day: date = START) -> Any:
    body = {"date": day.isoformat(), "items": items}
    return client.post(BULK, body, format="json")


def undo(client: APIClient, done: dict[str, Any]) -> Any:
    return client.delete(BULK, done, format="json")


def marked(client: APIClient, items: Any) -> dict[str, Any]:
    answer = mark(client, items)
    assert answer.status_code == 200, answer.content
    body: dict[str, Any] = answer.json()
    return body


def states(client: APIClient) -> dict[str, str | None]:
    return {row["mark_url"]: row["state"] for row in listed(client, START)}


def rows() -> list[dict[str, Any]]:
    return list(IntakeEvent.objects.order_by("pk").values())


def morning(client: APIClient, count: int = 5) -> int:
    names = (f"Substance {n}" for n in range(count))
    return started(
        client, *(item(name, schedule="morning", cadence=DAILY) for name in names)
    )


# --- the action ---------------------------------------------------------------------------


# scenario: daily-log-and-adherence::the-morning-in-one-tap
def test_the_other_four_are_marked_and_the_skipped_one_stays(owner: APIClient) -> None:
    pk = morning(owner)
    assert put(owner, address(pk, START, key=2)).status_code == 200
    assert put(owner, address(pk, START, key=2), "skipped").status_code == 200
    skipped = IntakeEvent.objects.get()
    others = [one(pk, key) for key in (0, 1, 3, 4)]
    done = marked(owner, [one(pk, key) for key in range(5)])
    assert done == {
        "date": START.isoformat(),
        "marked_at": NOON.isoformat(),
        "items": others,
    }
    assert list(states(owner).values()) == ["done", "done", "skipped", "done", "done"]
    assert IntakeEvent.objects.count() == 5
    assert IntakeEvent.objects.get(state="skipped") == skipped


def test_a_group_stores_what_single_marks_store(owner: APIClient) -> None:
    single, group = morning(owner, 2), morning(owner, 2)
    for key in range(2):
        assert put(owner, address(single, START, key=key)).status_code == 200
    marked(owner, [one(group, key) for key in range(2)])
    own = {"id", "protocol_id", "version_id"}
    stored = [
        (row["protocol_id"], {k: v for k, v in row.items() if k not in own})
        for row in rows()
    ]
    assert [row for pk, row in stored if pk == group] == [
        row for pk, row in stored if pk == single
    ]


def test_a_second_equal_action_marks_nothing(owner: APIClient, at: At) -> None:
    pk = morning(owner, 3)
    items = [one(pk, key) for key in range(3)]
    first = marked(owner, items)
    before = rows()
    at(timedelta(minutes=1))
    assert marked(owner, items) == {**first, "marked_at": None, "items": []}
    assert rows() == before


def test_a_stored_row_without_a_state_is_used_and_cleared(owner: APIClient) -> None:
    pk = morning(owner, 2)
    stored = row_without_state(ProtocolVersion.objects.get(protocol_id=pk), START)
    done = marked(owner, [one(pk, key) for key in range(2)])
    assert IntakeEvent.objects.count() == 2
    reused = IntakeEvent.objects.get(pk=stored.pk)
    assert (reused.state, reused.state_set_by) == ("done", reused.owner)
    assert undo(owner, done).status_code == 200
    assert IntakeEvent.objects.count() == 0


def test_an_item_neither_due_nor_marked_is_a_404_and_stores_nothing(
    owner: APIClient,
) -> None:
    pk = morning(owner, 2)
    other = client_of("p@example.com")
    for wrong in (
        one(pk, 2),
        one(pk, version=2),
        one(pk, nth=2),
        one(pk, nth=10**30),
        one(pk, -1),
        one(pk + 1),
    ):
        items = [one(pk), wrong]
        assert mark(owner, items).status_code == 404, wrong
        body = {"date": START.isoformat(), "marked_at": NOON.isoformat()}
        assert undo(owner, {**body, "items": items}).status_code == 404, wrong
    assert mark(other, [one(pk)]).status_code == 404
    assert mark(owner, [one(pk)], START - timedelta(days=1)).status_code == 404
    assert IntakeEvent.objects.count() == 0


def test_another_person_cannot_read_or_undo_the_marks(owner: APIClient) -> None:
    pk = morning(owner, 2)
    done = marked(owner, [one(pk), one(pk, 1)])
    before = rows()
    other = client_of("p@example.com")
    mine = morning(other, 1)
    refused = undo(other, {**done, "items": [one(mine), *done["items"]]})
    absent = undo(other, {**done, "items": [one(mine), one(10**6)]})
    assert (refused.status_code, absent.status_code) == (404, 404)
    assert refused.content == absent.content
    assert mark(other, [one(mine), one(pk)]).status_code == 404
    assert rows() == before


def test_a_day_out_of_bounds_is_refused(owner: APIClient, at: At) -> None:
    pk = morning(owner, 2)
    at(timedelta(days=400))
    now = START + timedelta(days=400)
    for days in (-367, 2):
        day = now + timedelta(days=days)
        answer = mark(owner, [one(pk)], day)
        assert (answer.status_code, set(answer.json())) == (400, {"detail"})
        body = {"date": day.isoformat(), "marked_at": NOON.isoformat()}
        assert undo(owner, {**body, "items": [one(pk)]}).status_code == 400
    assert IntakeEvent.objects.count() == 0
    for days in (-366, 0, 1):
        day = now + timedelta(days=days)
        assert mark(owner, [one(pk)], day).status_code == 200


def wrong_lists(pk: int) -> list[Any]:
    good = one(pk)
    return [
        None,
        {},
        "x",
        [],
        [good, good],
        [[]],
        ["\x00"],
        [{**good, "state": "done"}],
        [{k: v for k, v in good.items() if k != "key"}],
        [{**good, "\x00": 1}],
        *([{**good, "key": value}] for value in ("0", "\x00", None, 0.0, False, [])),
        [{**good, "occurrence": True}],
        [one(pk, nth=n) for n in range(1, MAX_GROUP + 2)],
    ]


def test_a_wrong_body_is_a_400_and_changes_nothing(owner: APIClient) -> None:
    pk = morning(owner, 2)
    done = marked(owner, [one(pk)])
    before = rows()
    day, moment = done["date"], done["marked_at"]
    for items in wrong_lists(pk):
        cache.clear()  # more requests than the rate limit allows
        for answer in (
            owner.post(BULK, {"date": day, "items": items}, format="json"),
            undo(owner, {**done, "items": items}),
        ):
            assert (answer.status_code, set(answer.json())) == (400, {"detail"}), items
    cache.clear()
    for body in ([], "x", None, {}, {"date": day}, {**done, "x": 1}):
        assert owner.post(BULK, body, format="json").status_code == 400, body
        assert owner.delete(BULK, body, format="json").status_code == 400, body
    for raw in (None, 1, True, "nope", f"{day}\x00", "2026-02-30"):
        for answer in (
            owner.post(BULK, {"date": raw, "items": [one(pk, 1)]}, format="json"),
            undo(owner, {**done, "date": raw}),
        ):
            assert (answer.status_code, set(answer.json())) == (400, {"date"}), raw
    for raw in (None, 1, "nope", f"{moment}\x00", day, "2026-03-02T12:00:00"):
        answer = undo(owner, {**done, "marked_at": raw})
        assert (answer.status_code, set(answer.json())) == (400, {"marked_at"}), raw
    assert rows() == before


# --- the undo -----------------------------------------------------------------------------


# scenario: daily-log-and-adherence::one-undo-for-the-group
def test_the_undo_clears_the_marks_of_that_action_and_no_other(
    owner: APIClient, at: At
) -> None:
    pk = morning(owner, 6)
    urls = [address(pk, START, key=key) for key in range(6)]
    assert put(owner, urls[0]).status_code == 200  # done, before the action
    at(timedelta(seconds=1))
    done = marked(owner, [one(pk, key) for key in range(4)])
    assert done["items"] == [one(pk, key) for key in (1, 2, 3)]
    at(timedelta(seconds=2))
    assert put(owner, urls[2], "partial").status_code == 200  # changed after it
    assert put(owner, urls[3]).status_code == 200  # confirmed after it, still done
    later = marked(owner, [one(pk, 4)])
    # Also when the list names intakes that the action did not mark.
    asked = {**done, "items": [one(pk, key) for key in range(6)]}
    answer = undo(owner, asked)
    assert answer.status_code == 200
    assert answer.json() == {"date": START.isoformat(), "items": [one(pk, 1)]}
    assert list(states(owner).values()) == [
        "done",
        None,
        "partial",
        "done",
        "done",
        None,
    ]
    assert undo(owner, done).json()["items"] == []  # a second undo finds nothing
    assert undo(owner, later).json()["items"] == [one(pk, 4)]


def test_the_undo_keeps_the_microseconds(owner: APIClient, at: At) -> None:
    pk = morning(owner, 1)
    at(timedelta(microseconds=123457))
    done = marked(owner, [one(pk)])
    assert done["marked_at"].startswith("2026-03-02T12:00:00.123457")
    near = {**done, "marked_at": (NOON + timedelta(microseconds=123456)).isoformat()}
    assert undo(owner, near).json()["items"] == []
    assert undo(owner, done).json()["items"] == [one(pk)]


# --- a plan that changes during the day ---------------------------------------------------


def test_an_intake_marked_under_another_version_is_left_alone(
    owner: APIClient, at: At
) -> None:
    names = ("Substance A", "Substance B")
    pk = started(owner, *(dosed("1", name) for name in names))
    first = marked(owner, [one(pk)])
    at(timedelta(minutes=1))
    change(owner, pk, interventions=[dosed("2", name) for name in names])
    second = marked(owner, [one(pk, key, version=2) for key in (0, 1)])
    assert second["items"] == [one(pk, 1, version=2)]
    assert IntakeEvent.objects.count() == 2
    # Addresses of the replaced version: of a marked intake, then of an unmarked one.
    assert marked(owner, [one(pk, 1)])["items"] == []
    assert undo(owner, second).json()["items"] == second["items"]
    assert mark(owner, [one(pk, 1)]).status_code == 404
    assert undo(owner, first).json()["items"] == first["items"]
    assert IntakeEvent.objects.count() == 0


def test_the_undo_works_after_the_plan_changed_and_one_mark_was_cleared(
    owner: APIClient,
) -> None:
    names = ("Substance A", "Substance B")
    pk = started(owner, *(dosed("1", name) for name in names))
    done = marked(owner, [one(pk), one(pk, 1)])
    change(owner, pk, interventions=[dosed("2", name) for name in names])
    assert owner.delete(address(pk, START)).status_code == 204
    assert undo(owner, done).json()["items"] == [one(pk, 1)]
    assert IntakeEvent.objects.count() == 0


# --- many intakes -------------------------------------------------------------------------


def test_the_number_of_queries_does_not_grow_with_the_intakes(owner: APIClient) -> None:
    """The reads are the same for 2 and for 130. Django itself splits a write in parts on
    SQLite (999 values a statement) and a delete in parts of 100 rows; no more than that."""

    def measured(items: list[dict[str, int]]) -> list[tuple[int, int]]:
        found = []
        with CaptureQueriesContext(connection) as asked:
            done = marked(owner, items)
        assert len(done["items"]) == len(items)
        found.append(split(asked))
        with CaptureQueriesContext(connection) as asked:
            answer = undo(owner, done)
        assert len(answer.json()["items"]) == len(items)
        found.append(split(asked))
        return found

    def split(asked: CaptureQueriesContext) -> tuple[int, int]:
        writes = sum(
            q["sql"].startswith(("INSERT", "UPDATE", "DELETE"))
            for q in asked.captured_queries
        )
        return len(asked) - writes, writes

    small = morning(owner, 2)
    few = measured([one(small), one(small, 1)])
    ten = {"mode": "daily", "times_per_day": 10}
    large = started(owner, *(item(f"Item {n}", cadence=ten) for n in range(13)))
    many = [one(large, key, nth=nth) for key in range(13) for nth in range(1, 11)]
    assert len(many) == 130
    lots = measured(many)
    assert [reads for reads, _ in lots] == [reads for reads, _ in few]
    for (_, writes), (_, before) in zip(lots, few, strict=True):
        assert before <= writes <= before + 1
    assert IntakeEvent.objects.count() == 0


# --- the demo -----------------------------------------------------------------------------


# scenario: daily-log-and-adherence::the-morning-in-one-tap
# scenario: daily-log-and-adherence::one-undo-for-the-group
def test_a_demo_persona_marks_a_group_and_undoes_it(
    settings: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.undo()  # the personas are loaded on the real day, as on staging
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    call_command("load_demo", personas=str(DATASET), verbosity=0)
    stored = rows()
    persona = next(
        p
        for p in APIClient().get("/api/demo/personas").json()
        if p["username"] == "self-tracker"
    )
    visitor = APIClient()
    login = {"username": persona["username"], "password": persona["password"]}
    assert visitor.post("/api/demo/login", login, format="json").status_code == 200
    day = timezone.now().date()

    def today() -> list[tuple[str, str | None]]:
        items = visitor.get(TODAY, {"date": day.isoformat()}).json()["items"]
        # What the page groups: the intakes that share the words of their time of day.
        assert len({i["time"] for i in items if i["kind"] == "intake"}) == 1
        assert items[0]["time"] is not None
        return [(i["mark_url"], i["state"]) for i in items if i["kind"] == "intake"]

    before = today()
    assert len(before) >= 2 and {state for _, state in before} == {None}
    group = []
    for url, _ in before:
        protocol, version, key, _, nth = url.removeprefix(INTAKES).strip("/").split("/")
        group.append(one(int(protocol), int(key), int(version), int(nth)))
    answer = mark(visitor, group, day)
    assert answer.status_code == 200, answer.content
    assert {state for _, state in today()} == {"done"}
    assert undo(visitor, answer.json()).json()["items"] == group
    assert today() == before
    assert rows() == stored

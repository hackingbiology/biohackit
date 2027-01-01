# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The state of an intake (M04 TG-b): due intakes are computed from a declared schedule, and
only a mark is stored. Synthetic values only. The clock is set to the first day."""

import sqlite3
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from decimals import write_wide
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from core.decimal_storage import stored_exactly
from protocols.due_intakes import IntakeAddress, intake_day, mark_intake
from protocols.intake import set_intake_state
from protocols.models import IntakeEvent, Protocol, ProtocolVersion
from tests.test_reviewed_rows import _migrate_sqlite

START = date(2026, 1, 1)
DAYS = [START + timedelta(days=n) for n in range(4)]
TWICE = {"mode": "daily", "times_per_day": 2}


@pytest.fixture(autouse=True)
def _clock(monkeypatch: pytest.MonkeyPatch) -> None:
    noon = datetime(START.year, START.month, START.day, 12, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: noon)


@pytest.fixture
def owner(db) -> User:
    return User.objects.create_user(email="o@example.com", password="correct-horse-9")


@pytest.fixture
def version(owner) -> ProtocolVersion:
    client = APIClient()
    client.force_authenticate(owner)
    items = [{"name": "x", "cadence": TWICE}]
    body = {"title": "Synthetic", "level": "medical", "interventions": items}
    pid = client.post("/api/protocols/", body, format="json").json()["id"]
    r = client.patch(
        f"/api/protocols/{pid}/", {"state": "active", "reason": "go"}, format="json"
    )
    assert r.status_code == 200, r.content
    return ProtocolVersion.objects.get(protocol_id=pid, number=1)


def _due(version: ProtocolVersion) -> list[IntakeEvent]:
    """The due intakes of the four days as rows that are not stored yet."""
    owner = version.protocol.owner
    return [
        IntakeEvent(
            owner=owner,
            protocol_id=version.protocol_id,
            version=version,
            intervention_key=str(intake.key),
            due_date=day,
            occurrence_index=intake.occurrence,
        )
        for day in DAYS
        for intake in intake_day(owner, day).intakes
    ]


def _first(version: ProtocolVersion, key: int = 0) -> IntakeAddress:
    return IntakeAddress(version.protocol_id, version.number, key, START, 1)


def _row_without_state(version: ProtocolVersion) -> IntakeEvent:
    """A row as an earlier version of the site stored it."""
    row = _due(version)[0]
    row.save()
    return row


def test_pending_event_has_no_state(version, owner) -> None:
    # scenario: daily-log-and-adherence::a-pending-event-has-no-state
    pending = [intake for day in DAYS for intake in intake_day(owner, day).intakes]
    assert len(pending) == 8
    assert all(intake.mark is None for intake in pending)
    row = _row_without_state(version)
    row.refresh_from_db()
    assert (row.state, row.state_set_by, row.state_set_at) == (None, None, None)
    counted = IntakeEvent.objects.filter(state__in=["done", "skipped", "missed"])
    assert counted.count() == 0


def test_reading_again_keeps_the_state_and_adds_no_duplicate(version, owner) -> None:
    first = mark_intake(owner, _first(version), "skipped", None, None)
    assert len(_due(version)) == 8
    assert mark_intake(owner, _first(version), "skipped", None, None).pk == first.pk
    assert IntakeEvent.objects.count() == 1
    first.refresh_from_db()
    assert first.state == "skipped"
    assert first.state_set_by == owner


def test_set_state_records_actor_time_amount(version, owner) -> None:
    event = mark_intake(owner, _first(version), "partial", "0.5", "mg")
    event.refresh_from_db()
    assert event.state == "partial" and event.state_set_by == owner
    assert event.state_set_at is not None
    assert str(event.entered_amount) == "0.5000000000" and event.entered_unit == "mg"


def test_set_state_refusals(version, owner) -> None:
    event = _due(version)[0]
    other = User.objects.create_user(email="p@example.com", password="correct-horse-9")
    with pytest.raises(PermissionError):
        set_intake_state(event, other, "done")
    with pytest.raises(ValueError, match="state must be one of"):
        set_intake_state(event, owner, "taken")
    with pytest.raises(ValueError, match="UCUM unit"):
        set_intake_state(event, owner, "done", "1", "")
    with pytest.raises(ValueError, match="needs an amount"):
        set_intake_state(event, owner, "done", None, "mg")
    with pytest.raises(ValueError, match="done or partial"):
        set_intake_state(event, owner, "skipped", "1", "mg")
    for bad in ("١٢", "1e3", "-1", "1,5", "", "x"):
        with pytest.raises(ValueError, match="amount"):
            set_intake_state(event, owner, "done", bad, "mg")
    with pytest.raises(ValueError, match="amount"):
        set_intake_state(event, owner, "done", 1.5, "mg")  # type: ignore[arg-type]
    assert event.state is None
    assert not IntakeEvent.objects.exists()


def test_amount_must_fit_the_column_exactly(version, owner) -> None:
    event = _due(version)[0]
    for too_precise in ("0.00000000001", "1" * 21):
        with pytest.raises(ValueError, match="amount"):
            set_intake_state(event, owner, "done", too_precise, "mg")
    set_intake_state(event, owner, "done", "12345.123456789", "mg")
    event.refresh_from_db()
    assert event.entered_amount == Decimal("12345.123456789")
    wide = "1" * 19 + "." + "1" * 10
    write_wide(
        lambda: set_intake_state(event, owner, "done", wide, "mg"), wide, "amount"
    )
    event.refresh_from_db()
    kept = (
        Decimal(wide) if stored_exactly(Decimal(wide)) else Decimal("12345.123456789")
    )
    assert event.entered_amount == kept


def test_unknown_intervention_key_refused(version, owner) -> None:
    for key in (5, -1):
        with pytest.raises(LookupError):
            mark_intake(owner, _first(version, key), "done", None, None)
    assert not IntakeEvent.objects.exists()


def test_db_refuses_state_without_actor(version) -> None:
    event = _row_without_state(version)
    with pytest.raises(IntegrityError), transaction.atomic():
        IntakeEvent.objects.filter(pk=event.pk).update(state="done")


def test_db_refuses_amount_without_unit(version) -> None:
    event = _row_without_state(version)
    with pytest.raises(IntegrityError), transaction.atomic():
        IntakeEvent.objects.filter(pk=event.pk).update(entered_amount=1)


def test_account_erasure_deletes_intake_events(version, owner) -> None:
    set_intake_state(_due(version)[0], owner, "done")
    assert IntakeEvent.objects.count() == 1
    client = APIClient()
    client.force_authenticate(owner)
    body = {"choice": "delete_everything", "confirm": True}
    r = client.post("/api/auth/me/erase/", body, format="json")
    assert r.status_code == 200, r.content
    assert IntakeEvent.objects.count() == 0


INDEX = "intake_event_owner_due_date"


def _index_columns() -> list[str] | None:
    with connection.cursor() as cursor:
        found = connection.introspection.get_constraints(
            cursor, IntakeEvent._meta.db_table
        )
    return found[INDEX]["columns"] if INDEX in found else None


@pytest.mark.django_db(transaction=True)
def test_the_index_migration_leaves_marked_and_unmarked_rows_unchanged() -> None:
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    executor.migrate([("protocols", "0010_exercise_profile_sessions")])
    try:
        assert _index_columns() is None
        owner = User.objects.create_user(email="m@example.com", password=None)
        protocol = Protocol.objects.create(
            owner=owner, title="Synthetic", tracked_since=START
        )
        version = ProtocolVersion.objects.create(
            protocol=protocol,
            number=1,
            actor=owner,
            snapshot={"interventions": []},
            created_at=timezone.now(),
        )
        mark = {"state": "done", "state_set_by": owner, "state_set_at": timezone.now()}
        for occurrence, state in ((1, mark), (2, {})):
            IntakeEvent.objects.create(
                owner=owner,
                protocol=protocol,
                version=version,
                intervention_key="0",
                due_date=START,
                occurrence_index=occurrence,
                **state,
            )
        before = list(IntakeEvent.objects.order_by("pk").values())
        assert [row["state"] for row in before] == ["done", None]
        MigrationExecutor(connection).migrate(latest)
        assert _index_columns() == ["owner_id", "due_date"]
        assert list(IntakeEvent.objects.order_by("pk").values()) == before
    finally:
        MigrationExecutor(connection).migrate(latest)


FILLERS = {"date": "2026-01-01", "datetime": "2026-01-01", "text": "[]"}


def _insert(db: sqlite3.Connection, table: str, **values: object) -> None:
    """One row with these values; every other required column gets a neutral one."""
    row = dict(values)
    for _, name, kind, required, _, _ in db.execute(f"PRAGMA table_info({table})"):
        if required and name not in row:
            row[name] = "" if kind.startswith("varchar") else FILLERS.get(kind, 0)
    marks = ", ".join("?" * len(row))
    db.execute(
        f"INSERT INTO {table} ({', '.join(row)}) VALUES ({marks})", [*row.values()]
    )


def _old_rows(db: sqlite3.Connection) -> None:
    """A marked intake and one without a state, of one invented person."""
    _insert(db, User._meta.db_table, id=1, email="m@example.com")
    _insert(db, "protocols_protocol", id=1, owner_id=1, state="draft")
    _insert(db, "protocols_protocolversion", id=1, protocol_id=1, actor_id=1, number=1)
    of = {"owner_id": 1, "protocol_id": 1, "version_id": 1, "intervention_key": "0"}
    mark = {"state": "done", "state_set_by_id": 1, "state_set_at": "2026-01-01"}
    _insert(db, "protocols_intakeevent", id=1, occurrence_index=1, **of, **mark)
    _insert(db, "protocols_intakeevent", id=2, occurrence_index=2, **of)
    db.commit()


def test_the_index_migration_applies_to_a_sqlite_file_with_rows(tmp_path: Path) -> None:
    """The default database, whatever engine the other tests run on."""

    def rows() -> list[tuple[object, ...]]:
        query = "SELECT * FROM protocols_intakeevent ORDER BY id"
        return db.execute(query).fetchall()

    _migrate_sqlite(tmp_path, "protocols", "0010")
    db = sqlite3.connect(tmp_path / "biohackit.sqlite3")
    _old_rows(db)
    before = rows()
    assert len(before) == 2
    db.close()
    _migrate_sqlite(tmp_path, "protocols", "0011")
    db = sqlite3.connect(tmp_path / "biohackit.sqlite3")
    assert rows() == before
    columns = db.execute(f"PRAGMA index_info({INDEX})").fetchall()
    assert [name for _, _, name in columns] == ["owner_id", "due_date"]
    db.close()

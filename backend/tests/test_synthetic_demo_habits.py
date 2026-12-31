# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Invented habits of the demo personas (x05 b3c2b): nutrition, exercise and therapy
sessions in the dataset check, in load_demo and in the provenance rows. "Therapy A", the
code 9999-1 and the days are fixtures."""

import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from core.cadence import Cadence, due_events
from demo.models import DemoProvenance
from protocols.models import (
    ExerciseProfile,
    ExerciseSessionEvent,
    NutritionAdherence,
    NutritionPlan,
    Therapy,
    TherapySessionEvent,
    TherapyType,
)

ROOT = Path(django_settings.BASE_DIR).parent
CHECK = ROOT / "tools" / "demo" / "check_dataset.py"
COMMITTED = ROOT / "data" / "demo" / "personas.json"
NOTE = "synthetic demo data, invented: not a measurement of any person"
SYNTHETIC = {"kind": "synthetic", "note": NOTE}
LOAD_DAY = date(2026, 2, 10)
# The provenance field of each record, with its model.
TARGETS = {
    "nutrition_plan": NutritionPlan,
    "nutrition_day": NutritionAdherence,
    "exercise_profile": ExerciseProfile,
    "exercise_session": ExerciseSessionEvent,
    "therapy": Therapy,
    "therapy_session": TherapySessionEvent,
}
Data = dict[str, Any]


def span(first: str, last: str, state: str | None, **more: str) -> Data:
    return {
        **more,
        "first_date": first,
        "last_date": last,
        "state": state,
        "provenance": dict(SYNTHETIC),
    }


def dataset() -> Data:
    """One persona with lab dates 5 January and 5 February 2026. 5 January is a Monday."""
    points = [
        {"date": day, "value": "1", "provenance": dict(SYNTHETIC)}
        for day in ("2026-01-05", "2026-02-05")
    ]
    return {
        "synthetic": True,
        "analytes": {"9999-1": "First thing"},
        "personas": [
            {
                "id": "self-tracker",
                "title": "Self-tracker",
                "labs": [{"loinc_code": "9999-1", "ucum": "mg/L", "points": points}],
                "therapies": [],
                "nutrition": {
                    "plan": {
                        "pattern": "intermittent_fasting",
                        "window_start": "12:00",
                        "window_end": "20:00",
                        "provenance": dict(SYNTHETIC),
                    },
                    "days": [
                        span("2026-01-05", "2026-01-08", "followed"),
                        span("2026-01-09", "2026-01-09", "deviated"),
                        span("2026-01-10", "2026-01-11", None),
                        span("2026-01-12", "2026-01-12", "followed"),
                    ],
                },
                "exercise": {
                    "profile": {
                        "strength": True,
                        "cardio": True,
                        "mobility": False,
                        "hiit": False,
                        "strength_cadence": {
                            "mode": "days_of_week",
                            "days_of_week": [1, 4],
                        },
                        "cardio_cadence": {"mode": "daily", "times_per_day": 2},
                        "start_date": "2026-01-05",
                        "provenance": dict(SYNTHETIC),
                    },
                    "sessions": [
                        span("2026-01-05", "2026-01-07", "done", kind="strength"),
                        span("2026-01-08", "2026-01-11", "skipped", kind="strength"),
                        span("2026-01-12", "2026-01-12", None, kind="strength"),
                        span("2026-01-05", "2026-01-06", "partial", kind="cardio"),
                    ],
                },
                "therapy_sessions": [
                    {
                        "name": "Therapy A",
                        "cadence": {"mode": "interval", "interval_days": 2},
                        "start_date": "2026-01-05",
                        "provenance": dict(SYNTHETIC),
                        "runs": [
                            span("2026-01-05", "2026-01-08", "done"),
                            span("2026-01-09", "2026-01-10", "missed"),
                            span("2026-01-11", "2026-01-12", None),
                        ],
                    }
                ],
            }
        ],
    }


def write(tmp_path: Path, data: Data) -> Path:
    folder = tmp_path / "data"
    folder.mkdir(exist_ok=True)
    path = folder / "personas.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def check(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECK), str(path.parent)],
        capture_output=True,
        text=True,
        check=False,
    )


def run(path: Path) -> str:
    out = StringIO()
    call_command("load_demo", personas=str(path), stdout=out)
    return out.getvalue()


def counts() -> dict[str, int]:
    return {
        **{name: model.objects.count() for name, model in TARGETS.items()},
        "types": TherapyType.objects.count(),
        "provenance": DemoProvenance.objects.count(),
    }


def client_of(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture(autouse=True)
def password(settings) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"


@pytest.fixture
def on_day(monkeypatch) -> Callable[[date], None]:
    """Set the load day; every service reads it from the same function."""
    return lambda day: monkeypatch.setattr(timezone, "localdate", lambda: day)


@pytest.fixture
def loaded(db, tmp_path, on_day) -> str:
    on_day(LOAD_DAY)
    return run(write(tmp_path, dataset()))


# --- dataset check -----------------------------------------------------------------


def test_habit_file_passes_the_check(tmp_path):
    result = check(write(tmp_path, dataset()))
    assert result.returncode == 0, result.stdout


def _in(*path: Any, **values: object) -> Callable[[Data], None]:
    """Set keys of the object at `path` inside the persona."""

    def change(data: Data) -> None:
        node: Any = data["personas"][0]
        for step in path:
            node = node[step]
        node.update(values)

    return change


def _without(*path: Any) -> Callable[[Data], None]:
    def change(data: Data) -> None:
        node: Any = data["personas"][0]
        for step in path[:-1]:
            node = node[step]
        del node[path[-1]]

    return change


PLAN = ("nutrition", "plan")
DAYS = ("nutrition", "days")
PROFILE = ("exercise", "profile")
SESSIONS = ("exercise", "sessions")
THERAPY = ("therapy_sessions", 0)
SAMPLED = {"kind": "sampled", "note": "sampled from distribution 9999-1/mg/L"}


# scenario: product-walkthrough::incoherent-cross-module-reference
@pytest.mark.parametrize(
    ("change", "message"),
    [
        # Closed keys: no food, calories, load, note, link or therapy setting.
        (_in("nutrition", foods=[]), "nutrition has an unknown key: foods"),
        (_in(*PLAN, calories="1"), "nutrition plan has an unknown key: calories"),
        (_in(*DAYS, 0, note="x"), "nutrition day has an unknown key: note"),
        (_in("exercise", post_url="x"), "exercise has an unknown key: post_url"),
        (_in(*PROFILE, load="1"), "exercise profile has an unknown key: load"),
        (_in(*SESSIONS, 0, minutes="1"), "session has an unknown key: minutes"),
        (_in(*THERAPY, temperature="1"), "plan has an unknown key: temperature"),
        (_in(*THERAPY, "runs", 0, duration="1"), "has an unknown key: duration"),
        (_in(*THERAPY, "cadence", minutes=1), "Therapy A has an unknown key: minutes"),
        (_in(*THERAPY, name="Therapy at 9 Cel"), "plain words, without a setting"),
        (_in(*THERAPY, name=None), "plain words, without a setting"),
        # Missing parts.
        (_without(*PLAN), "nutrition has no plan"),
        (_without(*PROFILE), "exercise has no profile"),
        (_without(*PROFILE, "hiit"), "exercise profile lacks the key hiit"),
        (_without(*THERAPY, "cadence"), "therapy Therapy A has no cadence"),
        (_in("nutrition", days=[]), "days must be a list that is not empty"),
        (_in("exercise", sessions=["x"]), "sessions holds something that is not an"),
        (_in(therapy_sessions={}), "therapy_sessions must be a list"),
        (_in(*THERAPY, runs=[]), "runs must be a list that is not empty"),
        # Known states and patterns.
        (_in(*DAYS, 0, state="done"), "nutrition day has an unknown state: done"),
        (_in(*SESSIONS, 0, state="followed"), "session has an unknown state: followed"),
        (_in(*THERAPY, "runs", 0, state=["done"]), "session has an unknown state"),
        (_in(*PLAN, pattern="grazing"), "unknown pattern: grazing"),
        # References that exist.
        (_in(*SESSIONS, 3, kind="mobility"), "does not plan: mobility"),
        (_in(*SESSIONS, 3, kind="chess"), "does not plan: chess"),
        (_in(*SESSIONS, 3, kind=["cardio"]), "does not plan: ['cardio']"),
        (_in(*PROFILE, cardio=False), "does not plan: cardio"),
        (_without(*SESSIONS, 3), "cardio sessions: none"),
        # No gap and no overlap, from the first day.
        (_in(*DAYS, 1, first_date="2026-01-10"), "nutrition days: a bad first or last"),
        (_in(*DAYS, 2, first_date="2026-01-11"), "nutrition days: a gap or an overlap"),
        (_in(*DAYS, 0, last_date="2026-01-09"), "nutrition days: a gap or an overlap"),
        (_in(*SESSIONS, 1, first_date="2026-01-09"), "strength sessions: a gap or an"),
        (_in(*SESSIONS, 0, last_date="2026-01-08"), "strength sessions: a gap or an"),
        (_in(*PROFILE, start_date="2026-01-06"), "strength sessions: a gap or an"),
        (_in(*THERAPY, "runs", 2, first_date="2026-01-12"), "Therapy A: a gap or an"),
        (_in(*THERAPY, "runs", 0, last_date="2026-01-09"), "Therapy A: a gap or an"),
        # Dates inside the lab dates of the persona.
        (_in(*DAYS, 0, first_date="2026-01-04"), "2026-01-04 is outside its lab dates"),
        (_in(*SESSIONS, 3, last_date="2026-02-06"), "2026-02-06 is outside its lab"),
        (_in(*PROFILE, start_date="2025-12-31"), "2025-12-31 is outside its lab dates"),
        (_in(*THERAPY, "runs", 2, last_date="2026-02-07"), "2026-02-07 is outside its"),
        (_in(*PROFILE, start_date="soon"), "exercise profile has a bad start_date"),
        (_in(*THERAPY, start_date=None), "therapy Therapy A has a bad start_date"),
        (_in(labs=[]), "has no lab date"),
        # Synthetic provenance on every part.
        (_in(*PLAN, provenance=SAMPLED), "a value of another origin"),
        (_in(*DAYS, 0, provenance=SAMPLED), "a value of another origin"),
        (_in(*PROFILE, provenance=None), "no provenance block"),
        (_in(*SESSIONS, 0, provenance={"kind": "synthetic"}), "lacks the note"),
        (_in(*THERAPY, provenance={**SYNTHETIC, "site": "x"}), "carries site"),
        (_in(*THERAPY, "runs", 0, provenance=SAMPLED), "a value of another origin"),
        # Only in a synthetic file.
        (lambda d: d.pop("synthetic"), "a persona has an unknown key: nutrition"),
    ],
)
def test_malformed_habits_refused(tmp_path, change, message):
    data = dataset()
    change(data)
    result = check(write(tmp_path, data))
    assert result.returncode == 1
    assert message in result.stdout
    assert "Traceback" not in result.stderr


# --- load_demo -----------------------------------------------------------------------


# scenario: product-walkthrough::synthetic-habits-loaded
def test_habits_are_returned_by_the_existing_routes(loaded):
    assert "1 nutrition plans, 6 nutrition days, 1 exercise profiles" in loaded
    assert "left out" not in loaded
    client = client_of(User.objects.get())
    plan = client.get("/api/protocols/nutrition/plan/").json()
    assert (plan["pattern"], plan["window_start"], plan["window_end"]) == (
        "intermittent_fasting",
        "12:00",
        "20:00",
    )
    assert plan["protein_percent"] is None
    window = {"from": "2026-01-05", "to": "2026-01-12"}
    days = client.get("/api/protocols/nutrition/adherence/", window).json()["days"]
    assert [d["state"] for d in days] == [
        *["followed"] * 4,
        "deviated",
        None,
        None,
        "followed",
    ]
    profile = client.get("/api/protocols/exercise/profile/").json()
    assert (profile["strength"], profile["mobility"]) == (True, False)
    assert profile["start_date"] == "2026-01-05"
    sessions = client.get("/api/protocols/exercise/sessions/", window).json()
    found = [
        (s["date"][-2:], s["kind"], s["state"])
        for s in sessions["sessions"]
        if s["kind"] == "strength" or s["state"]
    ]
    assert found == [
        ("05", "strength", "done"),
        *[("05", "cardio", "partial")] * 2,
        *[("06", "cardio", "partial")] * 2,
        ("08", "strength", "skipped"),
        ("12", "strength", None),
    ]
    (therapy,) = client.get("/api/protocols/therapies/").json()
    assert (therapy["therapy_type_name"], therapy["values"]) == ("Therapy A", [])
    (kind,) = client.get("/api/protocols/therapy-types/").json()
    assert kind["parameters"] == []
    rows = client.get(f"/api/protocols/therapies/{therapy['id']}/sessions/").json()
    past = [(r["due_date"][-2:], r["state"]) for r in rows["results"][:4]]
    assert past == [("05", "done"), ("07", "done"), ("09", "missed"), ("11", None)]


# scenario: product-walkthrough::synthetic-habits-loaded
def test_marks_are_dated_at_noon_of_their_day(loaded):
    marks = [
        *NutritionAdherence.objects.values_list("day", "state_set_at"),
        *ExerciseSessionEvent.objects.values_list("due_date", "state_set_at"),
        *TherapySessionEvent.objects.exclude(state=None).values_list(
            "due_date", "state_set_at"
        ),
    ]
    assert len(marks) == 6 + 6 + 3
    for day, moment in marks:
        assert moment == datetime(day.year, day.month, day.day, 12, tzinfo=UTC)


# scenario: product-walkthrough::synthetic-habits-loaded
def test_each_habit_record_has_one_synthetic_provenance_row(loaded):
    for name, model in TARGETS.items():
        rows = DemoProvenance.objects.filter(**{f"{name}__isnull": False})
        assert rows.count() == model.objects.count() > 0, name
        assert set(rows.values_list("kind", "note")) == {("synthetic", NOTE)}


def test_provenance_row_of_a_habit_needs_exactly_one_target(loaded):
    plan = DemoProvenance.objects.get(nutrition_plan__isnull=False)
    free = Therapy.objects.get()
    DemoProvenance.objects.filter(therapy=free).delete()
    for change in ({"therapy": free}, {"nutrition_plan": None}):
        with pytest.raises(IntegrityError), transaction.atomic():
            DemoProvenance.objects.filter(pk=plan.pk).update(**change)


# scenario: product-walkthrough::demo-today-list-is-not-empty
def test_due_sessions_from_the_load_day_are_listed_and_never_marked(loaded):
    client = client_of(User.objects.get())
    start = date(2026, 1, 5)
    for offset in range(15):
        day = LOAD_DAY + timedelta(days=offset)
        body = client.get("/api/daily-log/today/", {"date": day.isoformat()}).json()
        expected = ["cardio", "cardio"]
        if day.isoweekday() in (1, 4):
            expected.append("strength")
        if (day - start).days % 2 == 0:
            expected.append("Therapy A")
        assert sorted(i["name"] for i in body["items"]) == sorted(expected)
        assert {i["state"] for i in body["items"]} == {None}
    # No therapy session is made up between the file and the load day, or after day 14.
    days = TherapySessionEvent.objects.values_list("due_date", flat=True)
    last = LOAD_DAY + timedelta(days=14)
    assert not [d for d in days if date(2026, 1, 12) < d < LOAD_DAY or d > last]


# scenario: product-walkthrough::load-demo-reload-idempotent
def test_reload_replaces_the_habits(loaded, tmp_path):
    first = counts()
    user = User.objects.get()
    client = client_of(user)
    client.put(
        "/api/protocols/nutrition/adherence/2026-01-20/",
        {"state": "followed"},
        format="json",
    )
    client.post("/api/protocols/therapy-types/", {"name": "Own"}, format="json")
    assert counts() != first
    run(write(tmp_path, dataset()))
    assert counts() == first


# scenario: product-walkthrough::old-habit-days-left-out
def test_days_beyond_the_limit_are_left_out_and_counted(db, tmp_path, on_day):
    # The first accepted day is 366 days before the load day: 8 January 2026.
    on_day(date(2027, 1, 9))
    out = run(write(tmp_path, dataset()))
    limit = "(more than 366 days before the load day)"
    assert f"left out 3 nutrition days {limit}" in out
    assert f"left out 3 exercise days {limit}" in out  # 1 of strength, 2 of cardio
    assert f"left out 2 therapy days {limit}" in out
    days = NutritionAdherence.objects.values_list("day__day", "state")
    assert list(days) == [(8, "followed"), (9, "deviated"), (12, "followed")]
    session = ExerciseSessionEvent.objects.get()
    assert (session.due_date, session.state) == (date(2026, 1, 8), "skipped")
    past = TherapySessionEvent.objects.filter(due_date__lt="2027-01-09")
    assert list(past.values_list("due_date__day", "state")) == [
        (9, "missed"),
        (11, None),
    ]
    assert DemoProvenance.objects.filter(nutrition_day__isnull=False).count() == 3


# scenario: product-walkthrough::old-habit-days-left-out
def test_a_file_older_than_the_limit_keeps_plan_profile_and_therapy(
    db, tmp_path, on_day
):
    on_day(date(2028, 1, 1))
    out = run(write(tmp_path, dataset()))
    assert "left out 6 nutrition days" in out
    assert not NutritionAdherence.objects.exists()
    assert not ExerciseSessionEvent.objects.exists()
    assert NutritionPlan.objects.count() == ExerciseProfile.objects.count() == 1
    assert not TherapySessionEvent.objects.exclude(state=None).exists()
    assert TherapySessionEvent.objects.exists()


def _copy_therapy(data: Data) -> None:
    data["personas"][0]["therapy_sessions"] *= 2


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_in(*PLAN, window_end="12:00"), "nutrition cannot be stored"),
        (_in(*PLAN, protein_percent="30"), "nutrition cannot be stored"),
        (_in(*PROFILE, hiit="no"), "exercise cannot be stored"),
        (_in(*PROFILE, "cardio_cadence", mode="often"), "exercise cannot be stored"),
        (_in(*THERAPY, "cadence", interval_days=0), "therapy_sessions cannot be"),
        (_copy_therapy, "already have a therapy type with this name"),
        (_in(*DAYS, 3, last_date="2026-02-05"), "must end before the load day"),
        (_in(*SESSIONS, 3, last_date="2026-02-05"), "must end before the load day"),
        (_in(*THERAPY, "runs", 2, last_date="2026-02-05"), "must end before the load"),
    ],
)
def test_habits_that_cannot_be_stored_change_nothing(
    db, tmp_path, on_day, change, message
):
    on_day(date(2026, 2, 5))
    run(write(tmp_path, dataset()))
    ids = list(DemoProvenance.objects.order_by("pk").values_list("pk", flat=True))
    before = counts()
    data = dataset()
    change(data)
    with pytest.raises(CommandError, match=message):
        run(write(tmp_path, data))
    assert counts() == before
    after = DemoProvenance.objects.order_by("pk").values_list("pk", flat=True)
    assert list(after) == ids


# --- a changed record is no longer the loaded one --------------------------------------


# scenario: product-walkthrough::edited-habit-loses-its-provenance
@pytest.mark.parametrize(
    ("target", "url", "body"),
    [
        ("nutrition_plan", "nutrition/plan/", {"pattern": "conventional"}),
        (
            "nutrition_day",
            "nutrition/adherence/2026-01-05/",
            {"state": "deviated", "note": "typed"},
        ),
        (
            "exercise_profile",
            "exercise/profile/",
            dict.fromkeys(("strength", "cardio", "mobility", "hiit"), False),
        ),
        (
            "exercise_session",
            "exercise/sessions/2026-01-05/strength/1/",
            {"state": "missed"},
        ),
    ],
)
def test_record_edited_by_the_user_loses_its_row(loaded, target, url, body):
    before = DemoProvenance.objects.count()
    rows = DemoProvenance.objects.filter(**{f"{target}__isnull": False})
    own = rows.count()
    client = client_of(User.objects.get())
    response = client.put(f"/api/protocols/{url}", body, format="json")
    assert response.status_code == 200
    assert rows.count() == own - 1
    assert DemoProvenance.objects.count() == before - 1


# scenario: product-walkthrough::edited-habit-loses-its-provenance
def test_therapy_session_marked_by_the_user_loses_its_row(loaded):
    before = DemoProvenance.objects.count()
    event = TherapySessionEvent.objects.filter(due_date__gte=LOAD_DAY).first()
    assert event is not None
    url = f"/api/protocols/therapy-sessions/{event.pk}/state/"
    client = client_of(User.objects.get())
    assert client.post(url, {"state": "done"}, format="json").status_code == 200
    assert not DemoProvenance.objects.filter(therapy_session=event).exists()
    assert DemoProvenance.objects.count() == before - 1


# scenario: product-walkthrough::edited-habit-loses-its-provenance
def test_changed_therapy_loses_only_its_own_row(loaded):
    """No route changes a therapy today; the rule holds for any later one."""
    before = DemoProvenance.objects.count()
    therapy = Therapy.objects.get()
    therapy.cadence = {"mode": "daily"}
    therapy.save()
    assert not DemoProvenance.objects.filter(therapy=therapy).exists()
    assert DemoProvenance.objects.count() == before - 1


# --- the committed file ----------------------------------------------------------------


def committed() -> list[Data]:
    personas: list[Data] = json.loads(COMMITTED.read_text(encoding="utf-8"))["personas"]
    return personas


# scenario: product-walkthrough::committed-demo-dataset-passes-check-and-loads
def test_each_committed_persona_shows_its_habits(db, on_day):
    today = date(2026, 12, 31)
    on_day(today)
    assert "left out" not in run(COMMITTED)
    for persona in committed():
        client = client_of(User.objects.get(username=persona["id"]))
        assert client.get("/api/protocols/nutrition/plan/").status_code == 200
        assert client.get("/api/protocols/exercise/profile/").status_code == 200
        window = {"from": "2026-11-01", "to": "2026-11-30"}
        for part, key in (
            ("nutrition/adherence", "days"),
            ("exercise/sessions", "sessions"),
        ):
            rows = client.get(f"/api/protocols/{part}/", window).json()[key]
            assert any(row["state"] for row in rows)
        therapies = client.get("/api/protocols/therapies/").json()
        names = [t["name"] for t in persona.get("therapy_sessions", [])]
        assert [t["therapy_type_name"] for t in therapies] == names
        for therapy in therapies:
            url = f"/api/protocols/therapies/{therapy['id']}/sessions/"
            assert any(row["state"] for row in client.get(url).json()["results"])
        kinds = set()
        for offset in range(15):
            day = (today + timedelta(days=offset)).isoformat()
            items = client.get("/api/daily-log/today/", {"date": day}).json()["items"]
            assert {item["state"] for item in items} == {None}
            kinds |= {item["kind"] for item in items}
        sessions = {"therapy_session"} if names else set()
        assert kinds == {"intake", "exercise_session"} | sessions
    assert Therapy.objects.exists()


# scenario: product-walkthrough::committed-demo-dataset-passes-check-and-loads
# scenario: product-walkthrough::load-demo-reload-idempotent
def test_committed_file_loads_twice_on_an_empty_sqlite_database(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env |= {
        "BIOHACKIT_DATA_DIR": str(tmp_path),
        "BIOHACKIT_DEMO_PASSWORD": "demo-pass-phrase-9",
    }
    env.setdefault("SECRET_KEY", "test-only")
    load = ["load_demo", "--personas", str(COMMITTED)]
    tables = (
        *("protocols_nutritionplan", "protocols_nutritionadherence"),
        *("protocols_exerciseprofile", "protocols_exercisesessionevent"),
        *("protocols_therapy", "protocols_therapysessionevent"),
        "demo_demoprovenance",
    )
    found = []
    for command in (["migrate", "--noinput"], load, load):
        done = subprocess.run(
            [sys.executable, "manage.py", *command],
            cwd=django_settings.BASE_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        with closing(sqlite3.connect(tmp_path / "biohackit.sqlite3")) as db:
            found.append(
                [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables]
            )
    assert found[0] == [0] * len(tables)
    assert found[1] == found[2]
    assert (found[1][0], found[1][2], found[1][4]) == (3, 3, 2)


# scenario: product-walkthrough::old-habit-days-left-out
def test_committed_file_still_loads_after_the_limit(db, on_day):
    on_day(date(2027, 6, 1))
    out = run(COMMITTED)
    for what in ("nutrition days", "exercise days", "therapy days"):
        assert f" {what} (more than 366 days before the load day)" in out
    first = NutritionAdherence.objects.order_by("day").first()
    assert first is not None
    assert first.day == date(2026, 5, 31)


def test_committed_states_include_unmarked_skipped_and_deviated_days():
    for persona in committed():
        days = {r["state"] for r in persona["nutrition"]["days"]}
        assert days == {"followed", "deviated", None}
        sessions = {r["state"] for r in persona["exercise"]["sessions"]}
        assert {"done", "skipped", None} <= sessions


def test_each_committed_run_holds_a_due_session():
    """A run between two due days would give a state that nobody can see."""
    for persona in committed():
        profile = persona["exercise"]["profile"]
        plans = [
            (profile[f"{r['kind']}_cadence"], profile["start_date"], r)
            for r in persona["exercise"]["sessions"]
        ]
        for therapy in persona.get("therapy_sessions", []):
            plans += [
                (therapy["cadence"], therapy["start_date"], r) for r in therapy["runs"]
            ]
        for cadence, start, r in plans:
            days = [
                date.fromisoformat(d) for d in (start, r["first_date"], r["last_date"])
            ]
            assert due_events(Cadence.from_dict(cadence), *days), (persona["id"], r)

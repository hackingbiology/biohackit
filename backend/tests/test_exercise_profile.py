# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Declared exercise profile, session log and the declared activity level (M04 TG-j part 1).

Every activity, cadence, date and note below is fictitious test data, not a recommendation.
"""

import importlib
from datetime import date, timedelta

import pytest
from django.apps import apps
from django.core.cache import cache
from django.db import IntegrityError, migrations, transaction
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import User
from core.cadence import MAX_TIMES_PER_DAY
from protocols.models import ExerciseProfile, ExerciseSessionEvent, IntakeState
from protocols.nutrition import ADHERENCE_PAST_DAYS, MAX_NOTE
from protocols.therapy_schedule import MAX_RANGE_DAYS

TODAY = date(2026, 2, 1)  # a Sunday
START = date(2026, 1, 5)  # a Monday
MONDAY = date(2026, 1, 26)
PROFILE_URL = "/api/protocols/exercise/profile/"
SESSIONS_URL = "/api/protocols/exercise/sessions/"
TDEE_URL = "/api/protocols/nutrition/tdee/"
WEEKLY_MONDAY = {"mode": "days_of_week", "days_of_week": [1]}
EVERY_SECOND_DAY = {"mode": "interval", "interval_days": 2}
PROFILE = {
    "strength": True,
    "cardio": True,
    "mobility": False,
    "hiit": True,
    "strength_cadence": WEEKLY_MONDAY,
    "cardio_cadence": EVERY_SECOND_DAY,
    "start_date": START.isoformat(),
}
NO_CADENCE = {"strength": True, "cardio": False, "mobility": True, "hiit": False}
GYM_WORDS = ("set", "rep", "load", "weight", "duration", "met", "intensity", "factor")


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


def _put_profile(user: User, body: dict[str, object] | None = None, **changes: object):
    full = {**(PROFILE if body is None else body), **changes}
    return _client(user).put(PROFILE_URL, full, format="json")


def _session_url(day: date, kind: str = "strength", occurrence: int = 1) -> str:
    return f"{SESSIONS_URL}{day.isoformat()}/{kind}/{occurrence}/"


def _mark(user: User, day: date, kind: str = "strength", **body: object):
    return _client(user).put(_session_url(day, kind), body, format="json")


def _row_counts() -> dict[str, int]:
    return {m._meta.label: m._default_manager.count() for m in apps.get_models()}


def _field_names(model: type) -> set[str]:
    return {field.name for field in model._meta.get_fields()}


def test_profile_is_declared_at_activity_level_without_gym_detail(owner) -> None:
    # scenario: exercise-reporting::activity-declared-not-micro-managed
    assert _client(owner).get(PROFILE_URL).status_code == 404
    r = _put_profile(owner)
    assert r.status_code == 200, r.content
    read = _client(owner).get(PROFILE_URL).json()
    assert read == r.json()
    assert {key: read[key] for key in ("strength", "cardio", "mobility", "hiit")} == {
        "strength": True,
        "cardio": True,
        "mobility": False,
        "hiit": True,
    }
    assert read["strength_cadence"] == {
        "mode": "days_of_week",
        "times_per_day": 1,
        "days_of_week": [1],
        "interval_days": None,
    }
    assert read["mobility_cadence"] is None
    assert read["start_date"] == START.isoformat()
    # Nothing per set or per repetition is asked for, returned or storable.
    assert _field_names(ExerciseProfile) == {
        "id",
        "owner",
        "strength",
        "cardio",
        "mobility",
        "hiit",
        "strength_cadence",
        "cardio_cadence",
        "mobility_cadence",
        "start_date",
        "updated_at",
    }
    for name in set(read) | _field_names(ExerciseSessionEvent):
        assert not any(name.startswith(word) for word in GYM_WORDS), name


def test_a_profile_needs_only_the_four_answers(owner) -> None:
    # scenario: exercise-reporting::activity-declared-not-micro-managed
    before = _row_counts()
    r = _put_profile(owner, NO_CADENCE)
    assert r.status_code == 200, r.content
    after = _row_counts()
    assert {k for k in after if after[k] != before[k]} == {"protocols.ExerciseProfile"}
    stored = ExerciseProfile.objects.get(owner=owner)
    assert (stored.strength, stored.cardio, stored.mobility, stored.hiit) == (
        True,
        False,
        True,
        False,
    )
    assert (stored.strength_cadence, stored.cardio_cadence, stored.start_date) == (
        None,
        None,
        None,
    )
    day = _client(owner).get(SESSIONS_URL, {"date": MONDAY.isoformat()}).json()
    assert day["sessions"] == []


@pytest.mark.parametrize("key", ["sets", "reps", "load_kg", "met", "activity_factor"])
def test_gym_detail_and_met_keys_are_refused_and_never_stored(owner, key) -> None:
    # scenario: exercise-reporting::activity-declared-not-micro-managed
    r = _put_profile(owner, **{key: 3})
    assert r.status_code == 400
    assert r.json()["detail"] == f"unknown key: {key}"
    assert not ExerciseProfile.objects.exists()
    _put_profile(owner)
    r = _mark(owner, MONDAY, state="done", **{key: 3})
    assert r.status_code == 400
    assert r.json()["detail"] == f"unknown key: {key}"
    assert not ExerciseSessionEvent.objects.exists()


def test_saving_again_replaces_the_profile_and_fills_nothing_in(owner) -> None:
    _put_profile(owner)
    r = _put_profile(owner, NO_CADENCE)
    assert r.status_code == 200, r.content
    assert ExerciseProfile.objects.count() == 1
    read = _client(owner).get(PROFILE_URL).json()
    assert read["cardio"] is False
    assert read["strength_cadence"] is None and read["cardio_cadence"] is None
    assert read["start_date"] is None


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"strength": "yes"}, "strength must be true or false"),
        ({"hiit": None}, "hiit must be true or false"),
        ({"cardio": 1}, "cardio must be true or false"),
        (
            {"mobility_cadence": WEEKLY_MONDAY},
            "mobility_cadence can be given only when mobility is true",
        ),
        (
            {"start_date": None},
            "start_date must be a date such as 2026-01-31 when a cadence is given",
        ),
        (
            {"start_date": "31/01/2026"},
            "start_date must be a date such as 2026-01-31 when a cadence is given",
        ),
        ({"strength_cadence": "weekly"}, "cadence must be an object"),
        (
            {"strength_cadence": {"mode": "weekly"}},
            "mode must be one of daily, days_of_week, interval",
        ),
        (
            {"cardio_cadence": {"mode": "daily", "sets": 3}},
            "unknown cadence key: sets",
        ),
    ],
)
def test_a_wrong_profile_is_refused_with_the_reason(owner, changes, reason) -> None:
    r = _put_profile(owner, **changes)
    assert r.status_code == 400
    assert r.json()["detail"] == reason
    assert not ExerciseProfile.objects.exists()


def test_a_start_date_without_a_cadence_and_a_non_object_body_are_refused(
    owner,
) -> None:
    r = _put_profile(owner, NO_CADENCE, start_date=START.isoformat())
    assert r.status_code == 400
    assert r.json()["detail"] == "start_date can be given only with a cadence"
    r = _client(owner).put(PROFILE_URL, [True], format="json")
    assert r.status_code == 400
    assert not ExerciseProfile.objects.exists()


@pytest.mark.parametrize(
    "fields",
    [
        {"mobility": False, "mobility_cadence": WEEKLY_MONDAY, "start_date": START},
        {"strength": False, "strength_cadence": WEEKLY_MONDAY, "start_date": START},
        {"cardio": False, "cardio_cadence": WEEKLY_MONDAY, "start_date": START},
        {"strength_cadence": WEEKLY_MONDAY},
        {"start_date": START},
    ],
)
def test_the_database_refuses_an_inconsistent_profile(owner, fields) -> None:
    base = {"strength": True, "cardio": True, "mobility": True, "hiit": False}
    with pytest.raises(IntegrityError), transaction.atomic():
        ExerciseProfile.objects.create(owner=owner, **{**base, **fields})


@pytest.mark.parametrize(
    "fields",
    [{"kind": "hiit"}, {"state": "followed"}, {"occurrence_index": 0}],
)
def test_the_database_refuses_an_unknown_session_value(owner, fields) -> None:
    row = {
        "kind": "strength",
        "due_date": MONDAY,
        "occurrence_index": 1,
        "state": "done",
        "state_set_at": timezone.now(),
    }
    with pytest.raises(IntegrityError), transaction.atomic():
        ExerciseSessionEvent.objects.create(owner=owner, **{**row, **fields})


def test_the_database_keeps_one_row_per_session(owner) -> None:
    row = {
        "kind": "strength",
        "due_date": MONDAY,
        "occurrence_index": 1,
        "state": "done",
        "state_set_at": timezone.now(),
    }
    ExerciseSessionEvent.objects.create(owner=owner, **row)
    with pytest.raises(IntegrityError), transaction.atomic():
        ExerciseSessionEvent.objects.create(owner=owner, **row)


def test_migration_seeds_nothing(db) -> None:
    module = importlib.import_module(
        "protocols.migrations.0010_exercise_profile_sessions"
    )
    operations = module.Migration.operations
    assert operations
    for operation in operations:
        assert isinstance(operation, migrations.CreateModel)
    assert not ExerciseProfile.objects.exists()
    assert not ExerciseSessionEvent.objects.exists()


def test_a_due_weekly_strength_session_takes_each_of_the_four_states(owner) -> None:
    # scenario: exercise-reporting::weekly-strength-session-logged
    _put_profile(owner)
    listed = _client(owner).get(SESSIONS_URL, {"date": MONDAY.isoformat()}).json()
    assert listed["sessions"] == [
        {
            "date": MONDAY.isoformat(),
            "kind": "strength",
            "occurrence_index": 1,
            "state": None,
            "note": "",
            "state_set_at": None,
        }
    ]
    assert _client(owner).get(_session_url(MONDAY)).json()["state"] is None
    assert not ExerciseSessionEvent.objects.exists()
    assert IntakeState.values == ["done", "partial", "skipped", "missed"]
    for state in IntakeState.values:
        # Only the state is sent: no set-by-set detail is required.
        r = _mark(owner, MONDAY, state=state)
        assert r.status_code == 200, r.content
        assert r.json()["state"] == state
        assert _client(owner).get(_session_url(MONDAY)).json() == r.json()
    row = ExerciseSessionEvent.objects.get()
    assert (row.owner_id, row.kind, row.due_date, row.occurrence_index, row.state) == (
        owner.pk,
        "strength",
        MONDAY,
        1,
        "missed",
    )
    assert _field_names(ExerciseSessionEvent) == {
        "id",
        "owner",
        "kind",
        "due_date",
        "occurrence_index",
        "state",
        "note",
        "state_set_at",
    }


def test_a_note_goes_with_any_state_and_is_trimmed(owner) -> None:
    _put_profile(owner)
    r = _mark(owner, MONDAY, state="partial", note="  Stopped early.  ")
    assert r.status_code == 200, r.content
    assert r.json()["note"] == "Stopped early."
    assert r.json()["state_set_at"] is not None
    assert _mark(owner, MONDAY, state="done").json()["note"] == ""


def test_a_range_lists_planned_sessions_in_a_fixed_order(owner) -> None:
    _put_profile(owner)
    # 2026-01-19 is a Monday, 14 days after the start: strength and cardio are both due.
    assert _mark(owner, date(2026, 1, 19), "cardio", state="done").status_code == 200
    params = {"from": "2026-01-19", "to": "2026-01-22"}
    data = _client(owner).get(SESSIONS_URL, params).json()
    assert (data["from"], data["to"]) == ("2026-01-19", "2026-01-22")
    assert [(s["date"], s["kind"], s["state"]) for s in data["sessions"]] == [
        ("2026-01-19", "strength", None),
        ("2026-01-19", "cardio", "done"),
        ("2026-01-21", "cardio", None),
    ]
    assert ExerciseSessionEvent.objects.count() == 1


def test_no_session_is_planned_before_the_start_date(owner) -> None:
    _put_profile(owner)
    before = START - timedelta(days=7)
    data = _client(owner).get(SESSIONS_URL, {"date": before.isoformat()}).json()
    assert data["sessions"] == []
    assert _client(owner).get(_session_url(before)).status_code == 404


def test_several_sessions_a_day_are_told_apart_by_their_index(owner) -> None:
    twice = {"mode": "daily", "times_per_day": 2}
    _put_profile(owner, NO_CADENCE, mobility_cadence=twice, start_date="2026-01-05")
    url = _session_url(MONDAY, "mobility", 2)
    assert (
        _client(owner).put(url, {"state": "skipped"}, format="json").status_code == 200
    )
    data = _client(owner).get(SESSIONS_URL, {"date": MONDAY.isoformat()}).json()
    assert [(s["occurrence_index"], s["state"]) for s in data["sessions"]] == [
        (1, None),
        (2, "skipped"),
    ]
    assert _client(owner).get(_session_url(MONDAY, "mobility", 3)).status_code == 404


@pytest.mark.parametrize(
    ("params", "reason"),
    [
        ({}, "Give either date, or both from and to."),
        (
            {"date": "2026-01-26", "from": "2026-01-26", "to": "2026-01-27"},
            "Give either date, or both from and to.",
        ),
        ({"from": "2026-01-27", "to": "2026-01-26"}, "to must not be before from"),
        (
            {"from": "2026-01-01", "to": "2026-02-01"},
            f"the range must not exceed {MAX_RANGE_DAYS} days",
        ),
    ],
)
def test_a_wrong_range_is_refused(owner, params, reason) -> None:
    _put_profile(owner)
    r = _client(owner).get(SESSIONS_URL, params)
    assert r.status_code == 400
    assert r.json()["detail"] == reason


def test_the_longest_range_and_a_bad_date_are_handled(owner) -> None:
    _put_profile(owner)
    longest = {"from": "2026-01-01", "to": "2026-01-31"}
    assert MAX_RANGE_DAYS == 31
    assert _client(owner).get(SESSIONS_URL, longest).status_code == 200
    assert _client(owner).get(SESSIONS_URL, {"date": "soon"}).status_code == 400
    assert _client(owner).get(f"{SESSIONS_URL}soon/strength/1/").status_code == 400


def test_a_session_that_is_not_due_cannot_be_marked(owner) -> None:
    _put_profile(owner)
    tuesday = MONDAY + timedelta(days=1)
    assert _mark(owner, tuesday, state="done").status_code == 404
    assert _mark(owner, MONDAY, "mobility", state="done").status_code == 404
    assert _mark(owner, MONDAY, "hiit", state="done").status_code == 404
    for occurrence in (0, 2, MAX_TIMES_PER_DAY + 1):
        url = _session_url(MONDAY, "strength", occurrence)
        assert (
            _client(owner).put(url, {"state": "done"}, format="json").status_code == 404
        )
        assert _client(owner).get(url).status_code == 404
    assert not ExerciseSessionEvent.objects.exists()


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ({}, "state must be one of done, partial, skipped, missed"),
        ({"state": "followed"}, "state must be one of done, partial, skipped, missed"),
        ({"state": None}, "state must be one of done, partial, skipped, missed"),
        (
            {"state": "done", "note": "x" * (MAX_NOTE + 1)},
            f"note must be text of at most {MAX_NOTE} characters",
        ),
        (
            {"state": "done", "note": 5},
            f"note must be text of at most {MAX_NOTE} characters",
        ),
        (
            {"state": "done", "note": "a\x00b"},
            f"note must be text of at most {MAX_NOTE} characters",
        ),
    ],
)
def test_a_wrong_mark_is_refused_with_the_reason(owner, body, reason) -> None:
    _put_profile(owner)
    r = _mark(owner, MONDAY, **body)
    assert r.status_code == 400
    assert r.json()["detail"] == reason
    assert not ExerciseSessionEvent.objects.exists()


def test_the_longest_note_is_kept(owner) -> None:
    _put_profile(owner)
    r = _mark(owner, MONDAY, state="done", note="x" * MAX_NOTE)
    assert r.status_code == 200, r.content
    assert len(ExerciseSessionEvent.objects.get().note) == MAX_NOTE


def test_only_days_near_today_can_be_marked(owner) -> None:
    _put_profile(owner, start_date="2024-01-01")
    tomorrow = TODAY + timedelta(days=1)  # a Monday
    assert _mark(owner, tomorrow, state="done").status_code == 200
    later = tomorrow + timedelta(days=7)
    r = _mark(owner, later, state="done")
    assert r.status_code == 400
    assert r.json()["detail"] == "a day that has not come yet cannot be logged"
    old = date(2025, 1, 27)  # a Monday more than ADHERENCE_PAST_DAYS back
    assert (TODAY - old).days > ADHERENCE_PAST_DAYS
    assert _mark(owner, old, state="done").status_code == 400
    assert ExerciseSessionEvent.objects.count() == 1


def test_a_mark_can_be_removed_and_the_session_has_no_state_again(owner) -> None:
    _put_profile(owner)
    _mark(owner, MONDAY, state="skipped")
    client = _client(owner)
    assert client.delete(_session_url(MONDAY)).status_code == 204
    assert not ExerciseSessionEvent.objects.exists()
    assert client.get(_session_url(MONDAY)).json()["state"] is None
    assert client.delete(_session_url(MONDAY)).status_code == 404
    assert client.delete(_session_url(MONDAY, "hiit")).status_code == 404


def test_a_marked_session_stays_after_the_plan_changes(owner) -> None:
    _put_profile(owner)
    _mark(owner, MONDAY, state="done")
    _put_profile(owner, NO_CADENCE)
    data = _client(owner).get(SESSIONS_URL, {"date": MONDAY.isoformat()}).json()
    assert [(s["kind"], s["state"]) for s in data["sessions"]] == [("strength", "done")]
    assert _mark(owner, MONDAY, state="partial").status_code == 200
    assert _mark(owner, MONDAY, "cardio", state="done").status_code == 404


def test_another_users_profile_and_sessions_are_not_found(owner, stranger) -> None:
    _put_profile(owner)
    _mark(owner, MONDAY, state="done")
    other = _client(stranger)
    assert other.get(PROFILE_URL).status_code == 404
    assert other.get(_session_url(MONDAY)).status_code == 404
    assert _mark(stranger, MONDAY, state="missed").status_code == 404
    assert other.delete(_session_url(MONDAY)).status_code == 404
    listed = other.get(SESSIONS_URL, {"date": MONDAY.isoformat()}).json()
    assert listed["sessions"] == []
    assert ExerciseSessionEvent.objects.get().state == "done"
    assert ExerciseSessionEvent.objects.get().owner_id == owner.pk


def test_the_routes_need_a_signed_in_user(db) -> None:
    client = APIClient()
    assert client.get(PROFILE_URL).status_code in (401, 403)
    assert client.get(SESSIONS_URL, {"date": "2026-01-26"}).status_code in (401, 403)
    assert client.get(_session_url(MONDAY)).status_code in (401, 403)


def test_deleting_the_user_deletes_the_profile_and_the_sessions(owner) -> None:
    _put_profile(owner)
    _mark(owner, MONDAY, state="done")
    owner.delete()
    assert not ExerciseProfile.objects.exists()
    assert not ExerciseSessionEvent.objects.exists()


def _words_only(payload: object) -> bool:
    if isinstance(payload, dict):
        return all(_words_only(v) for v in payload.values())
    if isinstance(payload, list):
        return all(_words_only(v) for v in payload)
    return payload is None or isinstance(payload, str)


def test_declared_activity_level_reaches_the_tdee_read_without_met_values(
    owner,
) -> None:
    # scenario: exercise-reporting::activity-level-without-met-values
    before = _client(owner).get(TDEE_URL).json()
    assert before["activity_level"] is None
    assert "activity_level" in [m["code"] for m in before["missing"]]
    assert _put_profile(owner).status_code == 200
    r = _client(owner).get(TDEE_URL)
    data = r.json()
    assert "activity_level" not in [m["code"] for m in data["missing"]]
    assert data["activity_level"] == {
        "strength": "yes",
        "cardio": "yes",
        "mobility": "no",
        "hiit": "yes",
    }
    assert data["value"] is None and data["unit"] is None and data["formula"] is None
    assert "formula_source" in [m["code"] for m in data["missing"]]
    # No MET value, activity factor or numeric level: the response holds no number at all.
    assert _words_only(data)
    assert not any(ch.isdigit() for ch in r.content.decode())
    assert set(data) == {"value", "unit", "formula", "activity_level", "missing"}
    # No MET value is stored either: no model has a field for one.
    for model in (ExerciseProfile, ExerciseSessionEvent):
        for name in _field_names(model):
            assert "met" not in name and "factor" not in name and "level" not in name


def test_a_profile_with_every_answer_no_is_still_a_declaration(owner) -> None:
    none = {"strength": False, "cardio": False, "mobility": False, "hiit": False}
    assert _put_profile(owner, none).status_code == 200
    data = _client(owner).get(TDEE_URL).json()
    assert data["activity_level"] == dict.fromkeys(none, "no")
    assert "activity_level" not in [m["code"] for m in data["missing"]]
    assert data["value"] is None


def test_one_users_profile_does_not_change_another_users_tdee_read(
    owner, stranger
) -> None:
    _put_profile(owner)
    data = _client(stranger).get(TDEE_URL).json()
    assert data["activity_level"] is None
    assert "activity_level" in [m["code"] for m in data["missing"]]


def test_routes_are_rate_limited_per_user(
    owner, stranger, monkeypatch, settings
) -> None:
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["exercise"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "exercise": "2/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(owner)
    codes = [
        _put_profile(owner).status_code,
        client.get(SESSIONS_URL, {"date": MONDAY.isoformat()}).status_code,
        client.get(PROFILE_URL).status_code,
    ]
    assert codes == [200, 200, 429]
    assert _client(stranger).get(PROFILE_URL).status_code == 404

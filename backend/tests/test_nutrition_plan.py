# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Declared nutrition plan, day-by-day adherence and the TDEE read (M04 TG-h part 1).

Every pattern, window, share and note below is fictitious test data, not a recommendation.
"""

import importlib
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.apps import apps
from django.core.cache import cache
from django.db import IntegrityError, migrations, transaction
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Profile, User
from protocols.models import NutritionAdherence, NutritionPlan
from protocols.nutrition import ADHERENCE_PAST_DAYS, MAX_NOTE
from protocols.therapy_schedule import MAX_RANGE_DAYS

TODAY = date(2026, 2, 1)
DAY = date(2026, 1, 20)
PLAN_URL = "/api/protocols/nutrition/plan/"
LOG_URL = "/api/protocols/nutrition/adherence/"
TDEE_URL = "/api/protocols/nutrition/tdee/"
PLAN = {
    "pattern": "intermittent_fasting",
    "window_start": "12:00",
    "window_end": "20:00",
    "carbohydrate_percent": "40",
    "protein_percent": "30",
    "fat_percent": "30",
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


def _put_plan(user: User, **changes: object):
    body = {k: v for k, v in {**PLAN, **changes}.items() if v is not ...}
    return _client(user).put(PLAN_URL, body, format="json")


def _log(user: User, day: date, **body: object):
    return _client(user).put(f"{LOG_URL}{day.isoformat()}/", body, format="json")


def _row_counts() -> dict[str, int]:
    return {m._meta.label: m._default_manager.count() for m in apps.get_models()}


def test_pattern_and_window_are_recorded_as_declared(owner) -> None:
    # Not tagged `nutrition-management::fasting-pattern-declared-and-scheduled`: the
    # calendar and the meal-timed intakes of its AND clause are not built (M05, Q455).
    assert _client(owner).get(PLAN_URL).status_code == 404
    r = _put_plan(owner)
    assert r.status_code == 200, r.content
    read = _client(owner).get(PLAN_URL).json()
    assert read == r.json()
    assert (read["pattern"], read["window_start"], read["window_end"]) == (
        "intermittent_fasting",
        "12:00",
        "20:00",
    )


def test_macro_split_is_stored_and_read_back(owner) -> None:
    # scenario: nutrition-management::macro-split-recorded
    # "Shown on the profile" is served by the owner's plan read; no screen exists (Q455).
    split = {
        "carbohydrate_percent": "33.34",
        "protein_percent": "33.33",
        "fat_percent": "33.33",
    }
    assert _put_plan(owner, **split).status_code == 200
    stored = NutritionPlan.objects.get(owner=owner)
    assert (
        stored.carbohydrate_percent,
        stored.protein_percent,
        stored.fat_percent,
    ) == (Decimal("33.34"), Decimal("33.33"), Decimal("33.33"))
    read = _client(owner).get(PLAN_URL).json()
    assert {key: read[key] for key in split} == split


def test_saving_again_replaces_the_plan_and_fills_nothing_in(owner) -> None:
    _put_plan(owner)
    r = _put_plan(
        owner,
        pattern="conventional",
        window_start=...,
        window_end=...,
        carbohydrate_percent=...,
        protein_percent=...,
        fat_percent=...,
    )
    assert r.status_code == 200, r.content
    assert NutritionPlan.objects.count() == 1
    data = r.json()
    assert data.pop("updated_at")
    assert data == {
        "pattern": "conventional",
        "window_start": None,
        "window_end": None,
        "carbohydrate_percent": None,
        "protein_percent": None,
        "fat_percent": None,
    }


def test_integer_shares_and_a_window_across_midnight_are_accepted(owner) -> None:
    r = _put_plan(
        owner,
        window_start="20:00",
        window_end="04:00",
        carbohydrate_percent=0,
        protein_percent=100,
        fat_percent=0,
    )
    assert r.status_code == 200, r.content
    assert r.json()["carbohydrate_percent"] == "0.00"
    assert r.json()["protein_percent"] == "100.00"
    assert (r.json()["window_start"], r.json()["window_end"]) == ("20:00", "04:00")


@pytest.mark.parametrize(
    "changes",
    [
        {"pattern": "keto"},
        {"pattern": ...},
        {"pattern": None},
        {"window_end": ...},
        {"window_start": ...},
        {"window_start": "25:00"},
        {"window_start": "12:00:00"},
        {"window_start": 12},
        {"window_start": "20:00"},  # same as the end: no window
        {"fat_percent": ...},
        {"fat_percent": "31"},  # 101 in total
        {"fat_percent": "29.99"},  # 99.99 in total
        {"carbohydrate_percent": "-10", "protein_percent": "80"},
        {"carbohydrate_percent": -10, "protein_percent": 80},
        {"carbohydrate_percent": 40.0},
        {"carbohydrate_percent": True},
        {"carbohydrate_percent": "40.000"},
        {"carbohydrate_percent": "4e1"},
        {"carbohydrate_percent": "٤٠"},
        {"calories": 2000},
        {"foods": [{"fdc_id": 1}]},
    ],
)
def test_invalid_plan_is_refused_and_nothing_is_stored(owner, changes) -> None:
    r = _put_plan(owner, **changes)
    assert r.status_code == 400, r.content
    assert r.json()["detail"]
    assert not NutritionPlan.objects.exists()


def test_negative_share_is_named_in_the_refusal(owner) -> None:
    r = _put_plan(owner, carbohydrate_percent="-10", protein_percent="80")
    assert r.json()["detail"] == "carbohydrate_percent must not be negative"
    r = _put_plan(owner, fat_percent="31")
    assert "add up to 100" in r.json()["detail"]


def test_database_refuses_a_split_that_is_not_100_or_is_negative(owner) -> None:
    for shares in (("50", "30", "30"), ("-10", "80", "30"), ("40", "30", None)):
        with pytest.raises(IntegrityError), transaction.atomic():
            NutritionPlan.objects.create(
                owner=owner,
                pattern="omad",
                carbohydrate_percent=shares[0] and Decimal(shares[0]),
                protein_percent=Decimal(shares[1]),
                fat_percent=shares[2] and Decimal(shares[2]),
            )
    with pytest.raises(IntegrityError), transaction.atomic():
        NutritionPlan.objects.create(owner=owner, pattern="keto")


def test_saving_a_plan_stores_no_food_record(owner) -> None:
    # scenario: nutrition-management::no-food-record-is-stored
    before = _row_counts()
    assert _put_plan(owner).status_code == 200
    after = _row_counts()
    changed = {label for label in after if after[label] != before[label]}
    assert changed == {"protocols.NutritionPlan"}
    # The split is the user's declared shares, and no table for food data exists at all.
    plan = NutritionPlan.objects.get(owner=owner)
    assert (plan.carbohydrate_percent, plan.protein_percent, plan.fat_percent) == (
        Decimal("40"),
        Decimal("30"),
        Decimal("30"),
    )
    names = " ".join(m._meta.label_lower for m in apps.get_models())
    for word in ("food", "fdc", "openfoodfacts", "ciqual", "nutrient"):
        assert word not in names
    stored_fields = {f.name for f in NutritionPlan._meta.get_fields()}
    assert stored_fields == {
        "id",
        "owner",
        "pattern",
        "window_start",
        "window_end",
        "carbohydrate_percent",
        "protein_percent",
        "fat_percent",
        "updated_at",
    }


def test_migration_seeds_nothing(db) -> None:
    # scenario: nutrition-management::no-food-record-is-stored
    module = importlib.import_module(
        "protocols.migrations.0009_nutrition_plan_adherence"
    )
    operations = module.Migration.operations
    assert operations
    for operation in operations:
        assert isinstance(operation, migrations.CreateModel)
    assert not NutritionPlan.objects.exists()
    assert not NutritionAdherence.objects.exists()


def test_broken_fasting_window_is_logged_as_a_deviation_with_its_exception(
    owner,
) -> None:
    # scenario: nutrition-management::fasting-exception-logged
    _put_plan(owner)
    note = "Ate at 09:30, before the window."
    r = _log(owner, DAY, state="deviated", note=note)
    assert r.status_code == 200, r.content
    row = NutritionAdherence.objects.get(owner=owner, day=DAY)
    assert (row.state, row.note) == ("deviated", note)
    read = _client(owner).get(f"{LOG_URL}{DAY.isoformat()}/").json()
    assert read == r.json()
    assert (read["date"], read["state"], read["note"]) == (
        DAY.isoformat(),
        "deviated",
        note,
    )
    assert read["state_set_at"]


def test_a_day_with_no_row_has_no_state(owner) -> None:
    _put_plan(owner)
    _log(owner, DAY, state="followed")
    last = DAY + timedelta(days=2)
    r = _client(owner).get(LOG_URL, {"from": DAY.isoformat(), "to": last.isoformat()})
    assert r.status_code == 200, r.content
    data = r.json()
    assert (data["from"], data["to"]) == (DAY.isoformat(), last.isoformat())
    assert [(d["date"], d["state"]) for d in data["days"]] == [
        (DAY.isoformat(), "followed"),
        ((DAY + timedelta(days=1)).isoformat(), None),
        (last.isoformat(), None),
    ]
    assert data["days"][1] == {
        "date": (DAY + timedelta(days=1)).isoformat(),
        "state": None,
        "note": "",
        "state_set_at": None,
    }
    # Reading wrote nothing: still the one row the user set.
    assert NutritionAdherence.objects.count() == 1
    missing_day = (DAY + timedelta(days=1)).isoformat()
    assert _client(owner).get(f"{LOG_URL}{missing_day}/").status_code == 404


def test_a_day_can_be_changed_and_cleared_by_the_user(owner) -> None:
    _put_plan(owner)
    _log(owner, DAY, state="deviated", note="late dinner")
    r = _log(owner, DAY, state="followed")
    assert (r.json()["state"], r.json()["note"]) == ("followed", "")
    assert NutritionAdherence.objects.count() == 1
    url = f"{LOG_URL}{DAY.isoformat()}/"
    assert _client(owner).delete(url).status_code == 204
    assert not NutritionAdherence.objects.exists()
    assert _client(owner).delete(url).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"state": "done"},
        {"state": "partial"},
        {"state": None},
        {"state": "followed", "note": "a note needs a deviation"},
        {"state": "deviated", "note": 5},
        {"state": "deviated", "note": "x" * (MAX_NOTE + 1)},
    ],
)
def test_invalid_log_is_refused(owner, body) -> None:
    _put_plan(owner)
    assert _log(owner, DAY, **body).status_code == 400
    assert not NutritionAdherence.objects.exists()


def test_log_needs_a_plan_and_a_day_inside_the_bounds(owner) -> None:
    r = _log(owner, DAY, state="followed")
    assert r.status_code == 400 and "plan" in r.json()["detail"]
    _put_plan(owner)
    assert _log(owner, TODAY + timedelta(days=1), state="followed").status_code == 200
    assert _log(owner, TODAY + timedelta(days=2), state="followed").status_code == 400
    oldest = TODAY - timedelta(days=ADHERENCE_PAST_DAYS)
    assert _log(owner, oldest, state="followed").status_code == 200
    too_old = oldest - timedelta(days=1)
    assert _log(owner, too_old, state="followed").status_code == 400
    assert _client(owner).put(f"{LOG_URL}nope/", {}, format="json").status_code == 400
    assert NutritionAdherence.objects.count() == 2


def test_database_refuses_an_unknown_state_and_a_note_on_a_followed_day(owner) -> None:
    now = timezone.now()
    for state, note in (("done", ""), ("followed", "note")):
        with pytest.raises(IntegrityError), transaction.atomic():
            NutritionAdherence.objects.create(
                owner=owner, day=DAY, state=state, note=note, state_set_at=now
            )


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"from": DAY.isoformat()},
        {"to": DAY.isoformat()},
        {"from": "nope", "to": DAY.isoformat()},
        {"from": DAY.isoformat(), "to": (DAY - timedelta(days=1)).isoformat()},
        {
            "from": DAY.isoformat(),
            "to": (DAY + timedelta(days=MAX_RANGE_DAYS)).isoformat(),
        },
    ],
)
def test_invalid_range_is_refused(owner, params) -> None:
    assert _client(owner).get(LOG_URL, params).status_code == 400


def test_longest_range_lists_one_entry_per_day(owner) -> None:
    last = DAY + timedelta(days=MAX_RANGE_DAYS - 1)
    r = _client(owner).get(LOG_URL, {"from": DAY.isoformat(), "to": last.isoformat()})
    assert len(r.json()["days"]) == MAX_RANGE_DAYS
    assert {d["state"] for d in r.json()["days"]} == {None}


def test_another_user_gets_404_and_sees_no_row(owner, stranger) -> None:
    _put_plan(owner)
    _log(owner, DAY, state="deviated", note="private note")
    day_url = f"{LOG_URL}{DAY.isoformat()}/"
    other = _client(stranger)
    assert other.get(PLAN_URL).status_code == 404
    assert other.get(day_url).status_code == 404
    assert other.delete(day_url).status_code == 404
    listed = other.get(LOG_URL, {"from": DAY.isoformat(), "to": DAY.isoformat()})
    assert [d["state"] for d in listed.json()["days"]] == [None]
    assert "private note" not in listed.content.decode()
    # The stranger's own writes touch only their rows.
    assert _put_plan(stranger, pattern="omad").status_code == 200
    assert _log(stranger, DAY, state="followed").status_code == 200
    assert NutritionPlan.objects.get(owner=owner).pattern == "intermittent_fasting"
    assert NutritionAdherence.objects.get(owner=owner).state == "deviated"


def test_anonymous_is_refused(db) -> None:
    for url in (PLAN_URL, LOG_URL, f"{LOG_URL}{DAY.isoformat()}/", TDEE_URL):
        assert APIClient().get(url).status_code in (401, 403)


def test_deleting_the_user_deletes_the_plan_and_the_log(owner) -> None:
    _put_plan(owner)
    _log(owner, DAY, state="followed")
    owner.delete()
    assert not NutritionPlan.objects.exists()
    assert not NutritionAdherence.objects.exists()


def _no_number(payload: object) -> bool:
    if isinstance(payload, dict):
        return all(_no_number(v) for v in payload.values())
    if isinstance(payload, list):
        return all(_no_number(v) for v in payload)
    return payload is None or isinstance(payload, str)


def test_tdee_gives_no_number_and_names_what_is_missing(owner) -> None:
    # scenario: nutrition-management::no-source-no-number
    data = _client(owner).get(TDEE_URL).json()
    assert data["value"] is None and data["unit"] is None and data["formula"] is None
    assert [m["code"] for m in data["missing"]] == [
        "formula_source",
        "biological_profile",
        "activity_level",
    ]
    assert data["missing"][0]["message"] == (
        "No TDEE formula with a cited source is stored."
    )
    assert data["missing"][1]["fields"] == [
        "date_of_birth",
        "sex",
        "ethnicity",
        "height_cm",
    ]
    assert _no_number(data)
    assert not any(ch.isdigit() for ch in str(data))


def test_tdee_still_gives_no_number_with_a_full_profile_and_a_plan(owner) -> None:
    # scenario: nutrition-management::no-source-no-number
    # Not tagged `nutrition-management::tdee-from-profile-and-activity`: nothing is computed.
    Profile.objects.update_or_create(
        user=owner,
        defaults={
            "display_name": "owner",
            "date_of_birth": date(1990, 1, 1),
            "sex": "F",
            "ethnicity": "test",
            "height_cm": Decimal("170.0"),
        },
    )
    _put_plan(owner)
    data = _client(owner).get(TDEE_URL).json()
    assert data["value"] is None
    assert [m["code"] for m in data["missing"]] == ["formula_source", "activity_level"]
    assert _no_number(data)
    assert not any(ch.isdigit() for ch in str(data))
    assert _client(owner).post(TDEE_URL, {}, format="json").status_code == 405


def test_tdee_names_only_the_blank_profile_fields(owner) -> None:
    Profile.objects.update_or_create(
        user=owner, defaults={"display_name": "owner", "sex": "N"}
    )
    data = _client(owner).get(TDEE_URL).json()
    assert data["missing"][1]["fields"] == ["date_of_birth", "ethnicity", "height_cm"]


def test_routes_are_rate_limited_per_user(
    owner, stranger, monkeypatch, settings
) -> None:
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["nutrition"]
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "nutrition": "2/min"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    client = _client(owner)
    codes = [
        client.get(TDEE_URL).status_code,
        _put_plan(owner).status_code,
        client.get(PLAN_URL).status_code,
    ]
    assert codes == [200, 200, 429]
    assert _client(stranger).get(TDEE_URL).status_code == 200

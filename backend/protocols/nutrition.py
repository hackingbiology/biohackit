# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The user's declared nutrition plan and its day-by-day adherence (M04 TG-h part 1).

Everything stored here is what the owner declared: an eating pattern, an eating window and
a carbohydrate / protein / fat split. Nothing is filled in, nothing is seeded and no food
record is stored (Q141, Q142, Q145). A day is `followed` or `deviated` only when the owner
says so; a day with no row has no state. No energy-expenditure formula or factor is stored,
so `tdee_status` gives no number and names what is missing (Q143, Q153).
"""

import re
from datetime import date, time, timedelta
from decimal import Decimal
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from core.cadence import MAX_WINDOW_DAYS

from .models import (
    EatingPattern,
    ExerciseProfile,
    NutritionAdherence,
    NutritionAdherenceState,
    NutritionPlan,
)
from .therapy import _lock_owner
from .therapy_schedule import check_range

WINDOW_KEYS = ("window_start", "window_end")
SHARE_KEYS = ("carbohydrate_percent", "protein_percent", "fat_percent")
PLAN_KEYS = ("pattern", *WINDOW_KEYS, *SHARE_KEYS)
CLOCK = re.compile(r"([01][0-9]|2[0-3]):([0-5][0-9])", re.ASCII)
SHARE = re.compile(r"[0-9]{1,3}(?:\.[0-9]{1,2})?", re.ASCII)
SHARE_HINT = (
    'must be a share in percent from 0 to 100 with at most two decimals, such as "40" '
    'or "33.34"'
)
WHOLE = Decimal(100)
MAX_NOTE = 500
# A day can be logged at most this many days back, and one day past the server's date so
# that a user whose local date is already tomorrow can log today (Q454, defaults).
ADHERENCE_PAST_DAYS = MAX_WINDOW_DAYS
ADHERENCE_AHEAD_DAYS = 1
# The stored profile traits of `accounts-and-profiles` "Required biological profile".
PROFILE_FIELDS = ("date_of_birth", "sex", "ethnicity", "height_cm")
# The yes/no answers of the declared exercise profile (`ExerciseProfile`, M04 TG-j).
ACTIVITY_FIELDS = ("strength", "cardio", "mobility", "hiit")


def _clock(raw: Any, field: str) -> time:
    match = CLOCK.fullmatch(raw) if isinstance(raw, str) else None
    if match is None:
        raise ValueError(f'{field} must be a 24-hour time such as "12:00"')
    return time(int(match[1]), int(match[2]))


def _window(body: dict[str, Any]) -> tuple[time | None, time | None]:
    start, end = (body.get(key) for key in WINDOW_KEYS)
    if start is None and end is None:
        return None, None
    if start is None or end is None:
        raise ValueError("give both window_start and window_end, or neither")
    window = _clock(start, "window_start"), _clock(end, "window_end")
    if window[0] == window[1]:
        raise ValueError("window_start and window_end must differ")
    return window


def _share(raw: Any, field: str) -> Decimal:
    if isinstance(raw, int) and not isinstance(raw, bool):
        raw = str(raw)
    if isinstance(raw, str) and raw.strip().startswith("-"):
        raise ValueError(f"{field} must not be negative")
    if not isinstance(raw, str) or SHARE.fullmatch(raw.strip()) is None:
        raise ValueError(f"{field} {SHARE_HINT}")
    return Decimal(raw.strip())


def _shares(body: dict[str, Any]) -> tuple[Decimal | None, ...]:
    given = [key for key in SHARE_KEYS if body.get(key) is not None]
    if not given:
        return None, None, None
    if len(given) != len(SHARE_KEYS):
        raise ValueError(f"give all of {', '.join(SHARE_KEYS)}, or none")
    shares = tuple(_share(body[key], key) for key in SHARE_KEYS)
    if sum(shares) != WHOLE:
        raise ValueError(
            "the carbohydrate, protein and fat shares must add up to 100 "
            f"(they add up to {format(sum(shares), 'f')})"
        )
    return shares


def save_plan(owner: AbstractBaseUser, body: dict[str, Any]) -> NutritionPlan:
    """Store the owner's declared plan, replacing the previous one as a whole.

    Any key outside `PLAN_KEYS` (a food, a calorie target, a default) is refused, and a
    part that is not given is stored empty: nothing is filled in.
    """
    for key in body:
        if key not in PLAN_KEYS:
            raise ValueError(f"unknown key: {key}")
    pattern = body.get("pattern")
    if pattern not in EatingPattern.values:
        raise ValueError(f"pattern must be one of {', '.join(EatingPattern.values)}")
    start, end = _window(body)
    carbohydrate, protein, fat = _shares(body)
    with transaction.atomic():
        _lock_owner(owner)
        plan, _ = NutritionPlan.objects.update_or_create(
            owner_id=owner.pk,
            defaults={
                "pattern": pattern,
                "window_start": start,
                "window_end": end,
                "carbohydrate_percent": carbohydrate,
                "protein_percent": protein,
                "fat_percent": fat,
            },
        )
    return plan


def plan_of(owner: AbstractBaseUser) -> NutritionPlan | None:
    return NutritionPlan.objects.filter(owner_id=owner.pk).first()


def _check_day(day: date) -> None:
    today = timezone.localdate()
    latest = today + timedelta(days=ADHERENCE_AHEAD_DAYS)
    earliest = today - timedelta(days=ADHERENCE_PAST_DAYS)
    if day > latest:
        raise ValueError("a day that has not come yet cannot be logged")
    if day < earliest:
        raise ValueError(
            f"a day can be logged up to {ADHERENCE_PAST_DAYS} days back "
            f"(from {earliest.isoformat()})"
        )


def _note(raw: Any, state: str) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str) or len(raw.strip()) > MAX_NOTE or "\x00" in raw:
        raise ValueError(f"note must be text of at most {MAX_NOTE} characters")
    note = raw.strip()
    if note and state != NutritionAdherenceState.DEVIATED:
        raise ValueError("a note describes a deviation: give it with state deviated")
    return note


def set_adherence(
    owner: AbstractBaseUser, day: date, state: Any, note: Any
) -> NutritionAdherence:
    """The only write path for a nutrition day: the owner, explicitly, against their plan."""
    if state not in NutritionAdherenceState.values:
        raise ValueError(
            f"state must be one of {', '.join(NutritionAdherenceState.values)}"
        )
    clean_note = _note(note, state)
    _check_day(day)
    with transaction.atomic():
        _lock_owner(owner)
        if plan_of(owner) is None:
            raise ValueError("declare a nutrition plan before logging a day")
        row, _ = NutritionAdherence.objects.update_or_create(
            owner_id=owner.pk,
            day=day,
            defaults={
                "state": state,
                "note": clean_note,
                "state_set_at": timezone.now(),
            },
        )
    return row


def adherence_of(owner: AbstractBaseUser, day: date) -> NutritionAdherence | None:
    return NutritionAdherence.objects.filter(owner_id=owner.pk, day=day).first()


def clear_adherence(owner: AbstractBaseUser, day: date) -> bool:
    """Remove the owner's row of `day`, so the day has no state again; False if none."""
    deleted, _ = NutritionAdherence.objects.filter(owner_id=owner.pk, day=day).delete()
    return deleted > 0


def adherence_data(row: NutritionAdherence) -> dict[str, Any]:
    return {
        "date": row.day.isoformat(),
        "state": row.state,
        "note": row.note,
        "state_set_at": row.state_set_at.isoformat(),
    }


def adherence_days(
    owner: AbstractBaseUser, first: date, last: date
) -> list[dict[str, Any]]:
    """Every day from `first` to `last`; a day with no row has `state` null, never a guess."""
    check_range(first, last)
    rows = {
        row.day: row
        for row in NutritionAdherence.objects.filter(
            owner_id=owner.pk, day__range=(first, last)
        )
    }
    days = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return [
        adherence_data(rows[day])
        if day in rows
        else {"date": day.isoformat(), "state": None, "note": "", "state_set_at": None}
        for day in days
    ]


def _blank_profile_fields(owner: AbstractBaseUser) -> list[str]:
    profile = Profile.objects.filter(user_id=owner.pk).first()
    return [
        field
        for field in PROFILE_FIELDS
        if profile is None or getattr(profile, field) in (None, "")
    ]


def _declared_activities(owner: AbstractBaseUser) -> dict[str, str] | None:
    """The owner's declared exercise activities as words; None if nothing is declared."""
    profile = ExerciseProfile.objects.filter(owner_id=owner.pk).first()
    if profile is None:
        return None
    return {key: "yes" if getattr(profile, key) else "no" for key in ACTIVITY_FIELDS}


def tdee_status(owner: AbstractBaseUser) -> dict[str, Any]:
    """No TDEE number: no formula with a cited source is stored (Q153).

    `missing` names the absent source and inputs. The activity level is what the owner
    declared in their exercise profile (M04 TG-j), given as words; it is listed as missing
    until a profile is declared. This function holds no formula, no factor, no MET value
    and no constant, and turns no declaration into a number or a scale (Q143, Q477).
    """
    declared = _declared_activities(owner)
    missing: list[dict[str, Any]] = [
        {
            "code": "formula_source",
            "message": "No TDEE formula with a cited source is stored.",
        }
    ]
    blank = _blank_profile_fields(owner)
    if blank:
        missing.append(
            {
                "code": "biological_profile",
                "fields": blank,
                "message": "These parts of your biological profile are empty.",
            }
        )
    if declared is None:
        missing.append(
            {"code": "activity_level", "message": "No activity level is stored."}
        )
    return {
        "value": None,
        "unit": None,
        "formula": None,
        "activity_level": declared,
        "missing": missing,
    }

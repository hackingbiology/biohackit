# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The user's declared exercise profile and its session log (M04 TG-j part 1).

The profile says what the owner does (strength, cardio, mobility, HIIT yes or no) and,
for a planned activity, when (the typed cadence of `core.cadence`). A session is one due
occurrence of a planned activity; the owner marks it with one of the four stored states.
Nothing here asks for or stores sets, repetitions, loads, durations, intensities or MET
values (Q143), and no activity-level scale or number is derived (Q477). Due sessions are
computed on read; a row exists only for a session the owner marked.
"""

from datetime import date
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from core.cadence import Cadence, due_events

from .models import ExerciseKind, ExerciseProfile, ExerciseSessionEvent, IntakeState
from .nutrition import MAX_NOTE, _check_day
from .therapy import _lock_owner
from .therapy_schedule import check_range

KINDS: tuple[str, ...] = tuple(ExerciseKind.values)
ACTIVITY_KEYS = (*KINDS, "hiit")
CADENCE_KEYS = tuple(f"{kind}_cadence" for kind in KINDS)
PROFILE_KEYS = (*ACTIVITY_KEYS, *CADENCE_KEYS, "start_date")
# One session: (due date, kind, occurrence index within the day).
SessionKey = tuple[date, str, int]


def _declared(body: dict[str, Any], key: str) -> bool:
    value = body.get(key)
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be true or false")
    return value


def _cadence(body: dict[str, Any], kind: str, performed: bool) -> dict[str, Any] | None:
    raw = body.get(f"{kind}_cadence")
    if raw is None:
        return None
    if not performed:
        raise ValueError(f"{kind}_cadence can be given only when {kind} is true")
    return Cadence.from_dict(raw).to_dict()


def _start(raw: Any, planned: bool) -> date | None:
    if not planned:
        if raw is not None:
            raise ValueError("start_date can be given only with a cadence")
        return None
    try:
        return date.fromisoformat(raw if isinstance(raw, str) else "")
    except ValueError:
        raise ValueError(
            "start_date must be a date such as 2026-01-31 when a cadence is given"
        ) from None


def save_profile(owner: AbstractBaseUser, body: dict[str, Any]) -> ExerciseProfile:
    """Store the owner's declared profile, replacing the previous one as a whole.

    Any key outside `PROFILE_KEYS` (sets, reps, a load, a level) is refused, and a cadence
    that is not given is stored empty: nothing is filled in.
    """
    for key in body:
        if key not in PROFILE_KEYS:
            raise ValueError(f"unknown key: {key}")
    declared = {key: _declared(body, key) for key in ACTIVITY_KEYS}
    cadences = {
        f"{kind}_cadence": _cadence(body, kind, declared[kind]) for kind in KINDS
    }
    planned = any(cadence is not None for cadence in cadences.values())
    start = _start(body.get("start_date"), planned)
    with transaction.atomic():
        _lock_owner(owner)
        profile, _ = ExerciseProfile.objects.update_or_create(
            owner_id=owner.pk,
            defaults={**declared, **cadences, "start_date": start},
        )
    return profile


def profile_of(owner: AbstractBaseUser) -> ExerciseProfile | None:
    return ExerciseProfile.objects.filter(owner_id=owner.pk).first()


def profile_data(profile: ExerciseProfile) -> dict[str, Any]:
    return {
        **{key: getattr(profile, key) for key in (*ACTIVITY_KEYS, *CADENCE_KEYS)},
        "start_date": profile.start_date.isoformat() if profile.start_date else None,
        "updated_at": profile.updated_at.isoformat(),
    }


def _planned(
    profile: ExerciseProfile | None, first: date, last: date
) -> set[SessionKey]:
    """The sessions the profile's cadences make due from `first` to `last`."""
    if profile is None or profile.start_date is None:
        return set()
    keys: set[SessionKey] = set()
    for kind in KINDS:
        raw = getattr(profile, f"{kind}_cadence")
        if raw is not None:
            cadence = Cadence.from_dict(raw)
            pairs = due_events(cadence, profile.start_date, first, last)
            keys.update((day, kind, index) for day, index in pairs)
    return keys


def _order(key: SessionKey) -> tuple[date, int, int]:
    return key[0], KINDS.index(key[1]), key[2]


def _unmarked(key: SessionKey) -> dict[str, Any]:
    return {
        "date": key[0].isoformat(),
        "kind": key[1],
        "occurrence_index": key[2],
        "state": None,
        "note": "",
        "state_set_at": None,
    }


def session_data(row: ExerciseSessionEvent) -> dict[str, Any]:
    return {
        "date": row.due_date.isoformat(),
        "kind": row.kind,
        "occurrence_index": row.occurrence_index,
        "state": row.state,
        "note": row.note,
        "state_set_at": row.state_set_at.isoformat(),
    }


def due_sessions(
    owner: AbstractBaseUser, first: date, last: date
) -> list[dict[str, Any]]:
    """Planned and marked sessions from `first` to `last`, in a fixed order.

    A planned session nobody marked has `state` null, never a guess. A marked session
    stays listed after the cadence changes. Reading writes nothing.
    """
    check_range(first, last)
    stored = {
        (row.due_date, row.kind, row.occurrence_index): row
        for row in ExerciseSessionEvent.objects.filter(
            owner_id=owner.pk, due_date__range=(first, last)
        )
    }
    keys = _planned(profile_of(owner), first, last) | set(stored)
    return [
        session_data(stored[key]) if key in stored else _unmarked(key)
        for key in sorted(keys, key=_order)
    ]


def _stored(owner: AbstractBaseUser, key: SessionKey) -> ExerciseSessionEvent | None:
    return ExerciseSessionEvent.objects.filter(
        owner_id=owner.pk, due_date=key[0], kind=key[1], occurrence_index=key[2]
    ).first()


def session_of(owner: AbstractBaseUser, key: SessionKey) -> dict[str, Any] | None:
    """One session of the owner, marked or only planned; None if it is neither."""
    row = _stored(owner, key)
    if row is not None:
        return session_data(row)
    if key in _planned(profile_of(owner), key[0], key[0]):
        return _unmarked(key)
    return None


def _note(raw: Any) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str) or len(raw.strip()) > MAX_NOTE or "\x00" in raw:
        raise ValueError(f"note must be text of at most {MAX_NOTE} characters")
    return raw.strip()


def set_session_state(
    owner: AbstractBaseUser, key: SessionKey, state: Any, note: Any
) -> ExerciseSessionEvent:
    """The only write path for an exercise session: the owner, explicitly.

    Raises LookupError when the session is neither planned by the profile nor already
    marked: a state is never stored for a session that is not due.
    """
    if state not in IntakeState.values:
        raise ValueError(f"state must be one of {', '.join(IntakeState.values)}")
    clean_note = _note(note)
    _check_day(key[0])
    with transaction.atomic():
        _lock_owner(owner)
        if session_of(owner, key) is None:
            raise LookupError("no such session is due")
        row, _ = ExerciseSessionEvent.objects.update_or_create(
            owner_id=owner.pk,
            due_date=key[0],
            kind=key[1],
            occurrence_index=key[2],
            defaults={
                "state": state,
                "note": clean_note,
                "state_set_at": timezone.now(),
            },
        )
    return row


def clear_session(owner: AbstractBaseUser, key: SessionKey) -> bool:
    """Remove the owner's mark, so the session has no state again; False if none."""
    deleted, _ = ExerciseSessionEvent.objects.filter(
        owner_id=owner.pk, due_date=key[0], kind=key[1], occurrence_index=key[2]
    ).delete()
    return deleted > 0

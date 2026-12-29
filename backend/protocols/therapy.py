# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Therapy catalog, configured therapies and session events (M04 TG-g).

A therapy type is a row with named parameters (name + unit); adding one changes no model.
Nothing here supplies a default value or a permitted range (Q148). Sessions are generated
stateless; only the owner sets a state, by explicit action.
"""

import re
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from core.cadence import MAX_WINDOW_DAYS, Cadence, due_events
from core.decimal_storage import stored_exactly

from .intake import AMOUNT_FRACTION_DIGITS, AMOUNT_WHOLE_DIGITS, MAX_UNIT
from .models import (
    IntakeState,
    Therapy,
    TherapyParameter,
    TherapyParameterValue,
    TherapySessionEvent,
    TherapyType,
)

MAX_NAME = 200
PARAMETER_KEYS = ("name", "unit")
VALUE_KEYS = ("parameter", "value", "unit")
# Signed: a parameter such as a temperature in Cel may be below zero, and no sign limit
# has a cited source (Q209). The dose path keeps its own unsigned pattern.
SIGNED_VALUE = re.compile(r"(-?)([0-9]+)(?:\.([0-9]+))?", re.ASCII)
VALUE_HINT = (
    'must be a plain decimal string such as "6", "0.5" or "-3" (ASCII digits, '
    f"at most {AMOUNT_WHOLE_DIGITS} before and {AMOUNT_FRACTION_DIGITS} after the point)."
)
MAX_VALUE_TEXT = AMOUNT_WHOLE_DIGITS + AMOUNT_FRACTION_DIGITS + 2  # sign and point
# Sessions are created at most this many days after and before today (Q210, defaults).
SESSION_HORIZON_DAYS = MAX_WINDOW_DAYS
SESSION_PAST_DAYS = MAX_WINDOW_DAYS
# Storage caps: engineering defaults, not measured and not scientific limits (Q211).
MAX_SESSIONS_PER_THERAPY = 10_000
MAX_THERAPIES_PER_USER = 50
MAX_THERAPY_TYPES_PER_USER = 100
MAX_PARAMETERS_PER_TYPE = 50


def _lock_owner(owner: AbstractBaseUser) -> None:
    """Serialise the owner's creations so a count check cannot be raced past its cap."""
    get_user_model().objects.select_for_update().get(pk=owner.pk)


def _text(raw: Any, field: str, limit: int) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"{field} is required")
    text = raw.strip()
    if len(text) > limit or "\x00" in text:
        raise ValueError(f"{field} must be at most {limit} characters, without NUL")
    return text


def _items(raw: Any, field: str, keys: tuple[str, ...]) -> list[dict[str, Any]]:
    """A list of objects holding only `keys`: any other key (a default, a range) is refused."""
    if not isinstance(raw, list):
        raise ValueError(f"{field} must be a list")
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError(f"{field} must hold objects")
        for key in item:
            if key not in keys:
                raise ValueError(f"unknown {field} key: {key}")
    return raw


def _decimal(raw: Any) -> Decimal:
    if not isinstance(raw, str):
        raise ValueError(f"value {VALUE_HINT}")
    text = raw.strip()
    match = SIGNED_VALUE.fullmatch(text) if len(text) <= MAX_VALUE_TEXT else None
    if match is None:
        raise ValueError(f"value {VALUE_HINT}")
    if (
        len(match[2]) > AMOUNT_WHOLE_DIGITS
        or len(match[3] or "") > AMOUNT_FRACTION_DIGITS
    ):
        raise ValueError(f"value {VALUE_HINT}")
    value = Decimal(text)
    if not stored_exactly(value):
        raise ValueError(f"value {VALUE_HINT}")
    return value


def _parameter_pairs(parameters: Any) -> list[tuple[str, str]]:
    pairs = [
        (
            _text(item.get("name"), "parameter name", MAX_NAME),
            _text(item.get("unit"), "parameter unit", MAX_UNIT),
        )
        for item in _items(parameters, "parameters", PARAMETER_KEYS)
    ]
    if len(pairs) > MAX_PARAMETERS_PER_TYPE:
        raise ValueError(
            f"a therapy type can have at most {MAX_PARAMETERS_PER_TYPE} parameters"
        )
    names = [name for name, _ in pairs]
    if len(set(names)) != len(names):
        raise ValueError("parameter names must be unique within a therapy type")
    return pairs


def create_therapy_type(
    owner: AbstractBaseUser, name: Any, parameters: Any
) -> TherapyType:
    """Add a type to the owner's catalog with its parameters (name and unit only)."""
    clean_name = _text(name, "name", MAX_NAME)
    pairs = _parameter_pairs(parameters)
    with transaction.atomic():
        _lock_owner(owner)
        mine = TherapyType.objects.filter(owner_id=owner.pk)
        if mine.filter(name=clean_name).exists():
            raise ValueError("you already have a therapy type with this name")
        if mine.count() >= MAX_THERAPY_TYPES_PER_USER:
            raise ValueError(
                f"you can have at most {MAX_THERAPY_TYPES_PER_USER} therapy types"
            )
        therapy_type = TherapyType.objects.create(owner_id=owner.pk, name=clean_name)
        TherapyParameter.objects.bulk_create(
            [
                TherapyParameter(therapy_type=therapy_type, name=n, unit=u)
                for n, u in pairs
            ]
        )
    return therapy_type


def _clean_values(
    therapy_type: TherapyType, values: Any
) -> list[tuple[TherapyParameter, Decimal, str]]:
    defined = {p.name: p for p in therapy_type.parameters.all()}
    out: list[tuple[TherapyParameter, Decimal, str]] = []
    seen: set[str] = set()
    for item in _items(values, "values", VALUE_KEYS):
        name = _text(item.get("parameter"), "parameter", MAX_NAME)
        if name not in defined:
            raise ValueError(f"{name} is not a parameter of this therapy type")
        if name in seen:
            raise ValueError(f"{name} has more than one value")
        seen.add(name)
        unit = item.get("unit")
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError(f"the value of {name} needs a unit")
        if unit.strip() != defined[name].unit:
            raise ValueError(f"the unit of {name} must be {defined[name].unit}")
        out.append((defined[name], _decimal(item.get("value")), unit.strip()))
    return out


def configure_therapy(
    owner: AbstractBaseUser,
    therapy_type: TherapyType,
    cadence: Cadence,
    start_date: date,
    values: Any,
) -> Therapy:
    """Store the owner's therapy: type, cadence and each value with its unit."""
    if therapy_type.owner_id != owner.pk:
        raise PermissionError("only the owner can configure this therapy type")
    cleaned = _clean_values(therapy_type, values)
    with transaction.atomic():
        _lock_owner(owner)
        if Therapy.objects.filter(owner_id=owner.pk).count() >= MAX_THERAPIES_PER_USER:
            raise ValueError(f"you can have at most {MAX_THERAPIES_PER_USER} therapies")
        therapy = Therapy.objects.create(
            owner_id=owner.pk,
            therapy_type=therapy_type,
            cadence=cadence.to_dict(),
            start_date=start_date,
        )
        TherapyParameterValue.objects.bulk_create(
            [
                TherapyParameterValue(
                    therapy=therapy, parameter=parameter, value=value, unit=unit
                )
                for parameter, value, unit in cleaned
            ]
        )
    return therapy


def value_rows(therapy: Therapy) -> list[dict[str, str]]:
    """The stored values of a therapy, each with its parameter name and unit, as entered."""
    return [
        {
            "parameter": v.parameter.name,
            "value": format(v.value.normalize(), "f"),
            "unit": v.unit,
        }
        for v in therapy.values.all()
    ]


def _check_window(window_start: date, window_end: date) -> None:
    today = timezone.localdate()
    horizon = today + timedelta(days=SESSION_HORIZON_DAYS)
    earliest = today - timedelta(days=SESSION_PAST_DAYS)
    if window_end > horizon:
        raise ValueError(
            f"sessions can be created up to {SESSION_HORIZON_DAYS} days ahead "
            f"(until {horizon.isoformat()})"
        )
    if window_start < earliest:
        raise ValueError(
            f"sessions can be created up to {SESSION_PAST_DAYS} days back "
            f"(from {earliest.isoformat()})"
        )


def generate_therapy_sessions(
    therapy: Therapy, window_start: date, window_end: date
) -> list[TherapySessionEvent]:
    """Create the missing sessions of the window, all pending; existing rows are untouched.

    The window must lie between `SESSION_PAST_DAYS` before and `SESSION_HORIZON_DAYS`
    after today, and a therapy stores at most `MAX_SESSIONS_PER_THERAPY` sessions, so
    the rows one therapy can hold are bounded whatever windows are asked for.
    """
    _check_window(window_start, window_end)
    cadence = Cadence.from_dict(therapy.cadence)
    pairs = due_events(cadence, therapy.start_date, window_start, window_end)
    with transaction.atomic():
        Therapy.objects.select_for_update().get(pk=therapy.pk)
        stored = TherapySessionEvent.objects.filter(therapy=therapy)
        existing = set(
            stored.filter(due_date__range=(window_start, window_end)).values_list(
                "due_date", "occurrence_index"
            )
        )
        missing = [pair for pair in pairs if pair not in existing]
        if missing and stored.count() + len(missing) > MAX_SESSIONS_PER_THERAPY:
            raise ValueError(
                f"a therapy can store at most {MAX_SESSIONS_PER_THERAPY} sessions"
            )
        TherapySessionEvent.objects.bulk_create(
            [
                TherapySessionEvent(
                    owner_id=therapy.owner_id,
                    therapy=therapy,
                    due_date=day,
                    occurrence_index=index,
                )
                for day, index in missing
            ]
        )
    return list(
        TherapySessionEvent.objects.filter(
            therapy=therapy, due_date__in={day for day, _ in pairs}
        )
    )


def set_session_state(
    event: TherapySessionEvent, actor: AbstractBaseUser, state: Any
) -> TherapySessionEvent:
    """The only write path for `TherapySessionEvent.state`: the owner, explicitly."""
    if actor.pk != event.owner_id:
        raise PermissionError("only the owner can set a session state")
    if state not in IntakeState.values:
        raise ValueError(f"state must be one of {', '.join(IntakeState.values)}")
    event.state = state
    event.state_set_by = actor  # type: ignore[assignment]
    event.state_set_at = timezone.now()
    event.save()
    return event

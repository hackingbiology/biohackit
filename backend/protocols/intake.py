# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The mark of an intake (M04 TG-b): only the owner sets a state, by explicit action. What
is due is computed (`due_intakes.py`); an intake is stored when it is marked."""

from decimal import Decimal
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.utils import timezone

from core.decimal_storage import stored_exactly

from .facets import AMOUNT_HINT, MAX_AMOUNT, PLAIN_AMOUNT
from .models import IntakeEvent, IntakeState

MAX_UNIT = 100
AMOUNT_FRACTION_DIGITS = 10  # matches IntakeEvent.entered_amount decimal_places
AMOUNT_WHOLE_DIGITS = 20  # max_digits 30 minus decimal_places
WITH_AMOUNT = (IntakeState.DONE, IntakeState.PARTIAL)


def _clean_amount(amount: Any, unit: Any, state: str) -> tuple[Decimal | None, str]:
    if amount is None:
        if unit not in (None, ""):
            raise ValueError("a unit needs an amount")
        return None, ""
    if state not in WITH_AMOUNT:
        raise ValueError("an amount is allowed only with state done or partial")
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("an amount needs a UCUM unit")
    unit = unit.strip()
    if len(unit) > MAX_UNIT or "\x00" in unit:
        raise ValueError(f"unit must be at most {MAX_UNIT} characters, without NUL")
    if not isinstance(amount, str):
        raise ValueError(f"amount {AMOUNT_HINT}")
    text = amount.strip()
    if len(text) > MAX_AMOUNT or not PLAIN_AMOUNT.fullmatch(text):
        raise ValueError(f"amount {AMOUNT_HINT}")
    whole, _, fraction = text.partition(".")
    if len(whole) > AMOUNT_WHOLE_DIGITS or len(fraction) > AMOUNT_FRACTION_DIGITS:
        raise ValueError(f"amount {AMOUNT_HINT}")
    value = Decimal(text)
    if not stored_exactly(value):
        raise ValueError(f"amount {AMOUNT_HINT}")
    return value, unit


def set_intake_state(
    event: IntakeEvent,
    actor: AbstractBaseUser,
    state: str,
    entered_amount: str | None = None,
    entered_unit: str | None = None,
) -> IntakeEvent:
    """The only write path for `IntakeEvent.state`: the owner, explicitly."""
    if actor.pk != event.owner_id:
        raise PermissionError("only the owner can set an intake state")
    if state not in IntakeState.values:
        raise ValueError(f"state must be one of {', '.join(IntakeState.values)}")
    amount, unit = _clean_amount(entered_amount, entered_unit, state)
    event.state = state
    event.state_set_by = actor  # type: ignore[assignment]
    event.state_set_at = timezone.now()
    event.entered_amount = amount
    event.entered_unit = unit
    event.save()
    return event

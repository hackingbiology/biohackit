# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Date of birth, sex and height of a person: what `/api/me/about` reads and stores
(MVP1 1.2 part 1, design-about-me.md section 3). Codes only, no sentences. No limit of age
or height is set here: none has a source."""

import re
from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from .models import Profile, Sex, User
from .social import ensure_profile

DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
PLAIN_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
# What `Profile.height_cm` holds without rounding (a test compares the two).
FITTING_HEIGHT = re.compile(r"[0-9]{1,4}(?:\.[0-9])?")
MAX_SHOWN_KEY = 60


class AboutError(Exception):
    def __init__(self, code: str, field: str) -> None:
        super().__init__(code)
        self.code = code
        self.field = field


def _birth_date(text: str) -> date:
    if not DATE.fullmatch(text):
        raise AboutError("date_invalid", "date_of_birth")
    try:
        born = date.fromisoformat(text)
    except ValueError:
        raise AboutError("date_invalid", "date_of_birth") from None
    if born > timezone.now().date():
        raise AboutError("date_in_future", "date_of_birth")
    return born


def _sex(text: str) -> str:
    if text and text not in Sex.values:
        raise AboutError("sex_unknown", "sex")
    return text


def _height(text: str) -> Decimal:
    if not PLAIN_NUMBER.fullmatch(text) or not text.strip("0."):
        raise AboutError("height_invalid", "height_cm")
    if not FITTING_HEIGHT.fullmatch(text):
        raise AboutError("height_does_not_fit", "height_cm")
    return Decimal(text)


READERS: dict[str, Callable[[str], Any]] = {
    "date_of_birth": _birth_date,
    "sex": _sex,
    "height_cm": _height,
}


def _storable(text: str) -> bool:
    return "\x00" not in text and not any("\ud800" <= c <= "\udfff" for c in text)


def _read(field: str, value: Any) -> Any:
    if value is None:
        return "" if field == "sex" else None
    if not isinstance(value, str) or not _storable(value):
        raise AboutError("not_text", field)
    return READERS[field](value)


def read_changes(body: Any) -> dict[str, Any]:
    """The columns to change, or the first problem of the body."""
    if not isinstance(body, Mapping):
        raise AboutError("not_an_object", "")
    for key in body:
        if key not in READERS:
            shown = key[:MAX_SHOWN_KEY].encode("ascii", "backslashreplace")
            raise AboutError("unknown_field", shown.decode("ascii"))
    return {field: _read(field, body[field]) for field in READERS if field in body}


def about_data(user: User) -> dict[str, str | None]:
    """What is stored; an account without a profile has given nothing."""
    profile = Profile.objects.filter(user=user).first() or Profile()
    born, height = profile.date_of_birth, profile.height_cm
    return {
        "date_of_birth": None if born is None else born.isoformat(),
        "sex": profile.sex,
        "height_cm": None if height is None else str(height),
    }


@transaction.atomic
def change_about(user: User, body: Any) -> None:
    changes = read_changes(body)
    if not changes:
        return
    profile = ensure_profile(user)
    for field, value in changes.items():
        setattr(profile, field, value)
    profile.save(update_fields=[*changes, "updated_at"])

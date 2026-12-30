# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The owner as a range subject at a date: age in completed years, sex, ancestry."""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any

from accounts.models import Profile
from terminology.selectors import Subject


def completed_years(born: date, on: date) -> int | None:
    """Completed years at `on`, or None when `on` is before the birth date.

    A 29 February birth date has its anniversary on the last day of February in a
    non-leap year.
    """
    if on < born:
        return None
    years = on.year - born.year
    month, day = born.month, born.day
    if month == 2 and day == 29 and not calendar.isleap(on.year):
        day = 28
    if (on.month, on.day) < (month, day):
        years -= 1
    return years


def subject_at(user: Any, on: date) -> Subject:
    """The owner's stored profile at `on`; None fields stay unknown, never guessed."""
    profile = (
        Profile.objects.filter(user=user)
        .only("date_of_birth", "sex", "ethnicity")
        .first()
    )
    if profile is None:
        return Subject()
    born = profile.date_of_birth
    return Subject(
        age_years=None if born is None else completed_years(born, on),
        sex=profile.sex or None,
        ancestry=profile.ethnicity or None,
    )

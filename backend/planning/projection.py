# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The later dates of a test (M05 design 3.7), and the type under which the page shows a
reason (design 6.6, Q3648). Pure functions: no query, no AI, no sentence."""

from dataclasses import dataclass
from datetime import date, timedelta

from .due import PAUSED, DueItem
from .panel import (
    BASELINE,
    DECLARED_EFFICACY,
    DECLARED_SAFETY,
    SAFETY_CORE,
    SAFETY_RULE,
    Reason,
)

SAFETY = "safety"
EFFICACY = "efficacy"
OPTIONAL = "optional"
TYPES = (SAFETY, EFFICACY, BASELINE, OPTIONAL)
TYPE_OF_REASON = {
    SAFETY_CORE: SAFETY,
    SAFETY_RULE: SAFETY,
    DECLARED_SAFETY: SAFETY,
    DECLARED_EFFICACY: EFFICACY,
    BASELINE: BASELINE,
}
HORIZON_DAYS = 366


@dataclass(frozen=True)
class ProjectedDate:
    """A day that assumes each test is done on its date, or on the stated day if that
    date has passed."""

    date: date
    type: str
    reason: str


def type_of(reason: Reason) -> str:
    return OPTIONAL if reason.optional else TYPE_OF_REASON[reason.code]


def projected_dates(item: DueItem, day: date) -> tuple[ProjectedDate, ...]:
    """The dates after `day`, in order. They repeat the interval of the reason that gives
    the due date (Q3723); without one, or during a pause (Q3652), there are none."""
    first = item.reasons[0]
    interval = first.reason.interval_days
    if first.due_on is None or first.status == PAUSED or interval is None:
        return ()
    done_on = max(first.due_on, day)
    days_left = (day - done_on).days + HORIZON_DAYS
    return tuple(
        ProjectedDate(
            done_on + timedelta(days=days), type_of(first.reason), first.reason.code
        )
        for days in range(interval, days_left + 1, interval)
    )

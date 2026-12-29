# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only list of due therapy sessions for one owner (M04 TG-e part 2).

Built from stored `TherapySessionEvent` rows only: nothing is generated on read and a state
is only ever set by `protocols.therapy.set_session_state`. Parameter values and units are
those the owner entered; nothing is filled in. The list is read one page at a time and the
values of a therapy are given once per page, not on every session (Q376). A reminder is data for the app to show:
nothing is pushed or mailed (Q144).
"""

from collections.abc import Sequence
from datetime import date
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.db.models import QuerySet

from .models import TherapySessionEvent
from .therapy import value_rows

# Longest range one read may ask for: an engineering default, not measured (Q376).
MAX_RANGE_DAYS = 31


def check_range(first: date, last: date) -> None:
    """Refuse a reversed range or one longer than `MAX_RANGE_DAYS`."""
    if last < first:
        raise ValueError("to must not be before from")
    if (last - first).days + 1 > MAX_RANGE_DAYS:
        raise ValueError(f"the range must not exceed {MAX_RANGE_DAYS} days")


# Fixed and total (it ends with the id), so pages never overlap or skip a session.
ORDER = (
    "due_date",
    "therapy__therapy_type__name",
    "therapy_id",
    "occurrence_index",
    "id",
)


def due_therapy_sessions(
    owner: AbstractBaseUser, first: date, last: date
) -> QuerySet[TherapySessionEvent]:
    """Stored sessions of `owner` due from `first` to `last`, in `ORDER`; nothing is read yet."""
    check_range(first, last)
    return (
        TherapySessionEvent.objects.filter(owner=owner, due_date__range=(first, last))
        .select_related("therapy__therapy_type")
        .prefetch_related("therapy__values__parameter")
        .order_by(*ORDER)
    )


def _row(event: TherapySessionEvent) -> dict[str, Any]:
    return {
        "id": event.pk,
        "therapy": event.therapy_id,
        "therapy_type": event.therapy.therapy_type.name,
        "due_date": event.due_date.isoformat(),
        "occurrence_index": event.occurrence_index,
        "state": event.state,
    }


def _reminder(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "event_id": row["id"],
        "therapy_type": row["therapy_type"],
        "due_date": row["due_date"],
        "message": f"{row['therapy_type']} session is due and not marked yet.",
    }


def page_payload(events: Sequence[TherapySessionEvent]) -> dict[str, Any]:
    """One page of sessions, the values of each therapy on it (once), and its reminders."""
    rows = [_row(e) for e in events]
    therapies = {e.therapy_id: e.therapy for e in events}
    return {
        "sessions": rows,
        "therapies": {
            str(pk): {"therapy_type": t.therapy_type.name, "values": value_rows(t)}
            for pk, t in therapies.items()
        },
        "reminders": [_reminder(r) for r in rows if r["state"] is None],
    }

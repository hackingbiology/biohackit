# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The Today list (x03 e1a): what is due for one owner on one day, in one read.

Nothing is computed a second way: intakes come from `daily_intake_schedule`, therapy
sessions from `due_therapy_sessions` and exercise sessions from `exercise.due_sessions`.
Reading writes nothing and sets no state. Planned measurements are left out until M05
exists. `time` is the slot text the owner's protocol gives (Q162), or null. Each item
says with which method and at which address it is marked. What has no schedule is never
due, so it is named beside the items, in `no_schedule`.
"""

from datetime import date
from typing import Any

from django.contrib.auth.models import AbstractBaseUser

from . import exercise
from .daily_schedule import UNSCHEDULED, daily_intake_schedule
from .therapy_schedule import due_therapy_sessions

INTAKE = "intake"
THERAPY_SESSION = "therapy_session"
EXERCISE_SESSION = "exercise_session"


def _intakes(schedule: dict[str, Any]) -> list[dict[str, Any]]:
    rows = [row for group in schedule["groups"] for row in group["intakes"]]
    return [
        {
            "kind": INTAKE,
            "id": row["id"],
            "name": row["intervention"],
            "occurrence_index": row["occurrence_index"],
            "time": None if row["slot"] == UNSCHEDULED else row["slot"],
            "state": row["state"],
            "mark_url": row["mark_url"],
            "mark_method": "PUT",
        }
        for row in rows
    ]


def _therapy_sessions(owner: AbstractBaseUser, day: date) -> list[dict[str, Any]]:
    return [
        {
            "kind": THERAPY_SESSION,
            "id": event.pk,
            "name": event.therapy.therapy_type.name,
            "time": None,
            "state": event.state,
            "mark_url": f"/api/protocols/therapy-sessions/{event.pk}/state/",
            "mark_method": "POST",
        }
        for event in due_therapy_sessions(owner, day, day)
    ]


def _exercise_sessions(owner: AbstractBaseUser, day: date) -> list[dict[str, Any]]:
    return [
        {
            "kind": EXERCISE_SESSION,
            "key": f"{row['date']}/{row['kind']}/{row['occurrence_index']}",
            "name": row["kind"],
            "time": None,
            "state": row["state"],
            "mark_url": (
                f"/api/protocols/exercise/sessions/{row['date']}/{row['kind']}"
                f"/{row['occurrence_index']}/"
            ),
            "mark_method": "PUT",
        }
        for row in exercise.due_sessions(owner, day, day)
    ]


def today_items(owner: AbstractBaseUser, day: date) -> dict[str, Any]:
    """Due intakes, then therapy sessions, then exercise sessions, each in its own order;
    beside them, the interventions without a schedule."""
    schedule = daily_intake_schedule(owner, day)
    return {
        "date": day.isoformat(),
        "items": [
            *_intakes(schedule),
            *_therapy_sessions(owner, day),
            *_exercise_sessions(owner, day),
        ],
        "no_schedule": schedule["no_schedule"],
    }

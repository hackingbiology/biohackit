# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only daily intake schedule for one owner and day (M04 TG-e part 1).

Nothing here writes, and what is due is computed by `protocols.due_intakes`. The
dose is copied from the version snapshot; absent in the snapshot, it stays empty. The slot is
the snapshot's own `schedule` text (Q162); nothing is invented. A reminder is data for the
app to show: nothing is pushed or mailed (Q144).
"""

from datetime import date
from typing import Any

from django.contrib.auth.models import AbstractBaseUser

from .due_intakes import Intake, intakes_on
from .facets import is_per_weight

UNSCHEDULED = ""


def _dose(item: dict[str, Any]) -> dict[str, Any]:
    """Dose as stored. A per-weight item has no absolute dose: none is derived from it."""
    dose: dict[str, Any] = {
        "amount": item.get("amount", ""),
        "unit": item.get("unit", ""),
        "basis": item.get("basis", "absolute"),
        "provenance": item.get("provenance", ""),
        "provenance_source": item.get("provenance_source", ""),
    }
    if is_per_weight(dose):
        dose["absolute_dose"] = None
    return dose


def _slot(intake: Intake) -> str:
    slot: str = intake.item.get("schedule", UNSCHEDULED)
    return slot


def _row(intake: Intake) -> dict[str, Any]:
    mark = intake.mark
    return {
        "id": None if mark is None else mark.pk,
        "protocol": intake.version.protocol_id,
        "intervention_key": str(intake.key),
        "intervention": intake.item["name"],
        "occurrence_index": intake.occurrence,
        "dose": _dose(intake.item),
        "slot": _slot(intake),
        "state": None if mark is None else mark.state,
        "mark_url": intake.address.url,
        "marked_before_change": intake.before_change,
    }


def _sort_key(intake: Intake) -> tuple[Any, ...]:
    # A named slot sorts before the unscheduled bucket; ties broken by the address, so
    # that marking an intake never moves it.
    slot = _slot(intake)
    return (
        slot == UNSCHEDULED,
        slot,
        intake.item["name"],
        intake.version.protocol_id,
        intake.key,
        intake.occurrence,
        intake.version.number,
    )


def _reminder(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "mark_url": row["mark_url"],
        "intervention": row["intervention"],
        "slot": row["slot"],
        "message": f"{row['intervention']} is due and not marked yet.",
    }


def daily_intake_schedule(owner: AbstractBaseUser, day: date) -> dict[str, Any]:
    """The intakes of `owner` on `day`, grouped by slot, plus a reminder per unmarked one."""
    rows = [_row(intake) for intake in sorted(intakes_on(owner, day), key=_sort_key)]
    groups: list[dict[str, Any]] = []
    for row in rows:
        if not groups or groups[-1]["slot"] != row["slot"]:
            groups.append({"slot": row["slot"], "intakes": []})
        groups[-1]["intakes"].append(row)
    return {
        "date": day.isoformat(),
        "groups": groups,
        "reminders": [_reminder(r) for r in rows if r["state"] is None],
    }

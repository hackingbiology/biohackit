# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The plan of one person for one day (M05 design 5): read the rows, compute, store
nothing."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from accounts.models import User

from .due import DuePlan, compute_due
from .panel import Gap, compute_panel
from .selectors import Requirement, requirements, stored_inputs


@dataclass(frozen=True)
class Plan:
    """`gaps` are those of the panel; the gaps of the results are in `due`."""

    due: DuePlan
    gaps: tuple[Gap, ...]
    titles: Mapping[int, str]
    requirements: Mapping[str, tuple[Requirement, ...]]


def plan_for(owner: User, day: date) -> Plan:
    stored = stored_inputs(owner, day)
    panel = compute_panel(stored.plan)
    return Plan(
        due=compute_due(panel, stored.due),
        gaps=panel.gaps,
        titles=stored.titles,
        requirements=requirements(item.analyte.loinc_code for item in panel.items),
    )

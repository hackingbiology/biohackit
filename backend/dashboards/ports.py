# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Ports to modules M09 does not own (design D15).

Until the owning module exists a port answers `unavailable` with the reason
`module_not_available`; it never guesses a number.
"""

from __future__ import annotations

from typing import Any, Literal, TypedDict


class Unavailable(TypedDict):
    status: Literal["unavailable"]
    reason: Literal["module_not_available"]


class PlanUnavailable(Unavailable):
    items: list[Any]
    gaps: None


LATER_CODES: tuple[str, ...] = ("cohort", "percentile", "evidence")


def unavailable() -> Unavailable:
    return {"status": "unavailable", "reason": "module_not_available"}


def later_parts() -> list[dict[str, str]]:
    """The parts supplied by M12 and M07, in the order of the Dashboard contract."""
    return [{"code": code, **unavailable()} for code in LATER_CODES]


def plan(user: Any) -> PlanUnavailable:
    """The plan from measurement-planning (M05); unavailable until that module exists."""
    return {
        **unavailable(),
        "items": [],
        "gaps": None,
    }

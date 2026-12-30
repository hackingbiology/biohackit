# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Owner dashboard API (M09 a1). The empty answer for a user without data."""

from __future__ import annotations

from datetime import date
from typing import Any

from django.utils import timezone
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from accounts.models import Profile

from . import ports


def _person(user: Any) -> str:
    profile = Profile.objects.filter(user=user).only("display_name").first()
    if profile is not None:
        return str(profile.display_name)
    return str(user.username or "")


def _actions() -> list[dict[str, Any]]:
    return [
        {"code": "add_lab_report", "count": None},
        {"code": "import_csv", "count": None},
        {"code": "describe_protocol", "count": None},
        {"code": "prepare_for_doctor", "count": None},
    ]


def dashboard_for(user: Any, *, today: date | None = None) -> dict[str, Any]:
    """The Dashboard answer for a user without data (design 6.1 empty state)."""
    plan = ports.plan(user)
    return {
        "person": _person(user),
        "as_of": (today or timezone.now().date()).isoformat(),
        "attention": {
            "items": list(plan["items"]),
            "plan_status": plan["status"],
            "plan_gaps": plan["gaps"],
        },
        "headline": {
            "kind": "coverage",
            "age_delta": None,
            "coverage": {
                "groups_with_results": 0,
                "groups": 0,
                "newest": None,
                "newest_days": None,
            },
            "reason": "no_clock_reading",
            "missing": [],
        },
        "actions": _actions(),
        "protocols": [],
        "groups_status": "not_determinable",
        "groups_reason": "no_groups_defined",
        "groups": [],
        "clocks": [],
        "later": ports.later_parts(),
    }


class DashboardView(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "dashboard"

    def get(self, request: Request) -> Response:
        return Response(dashboard_for(request.user))

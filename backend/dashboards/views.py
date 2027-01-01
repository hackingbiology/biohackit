# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Owner dashboard API (M09 a1 and a2). Empty state and one marker over time."""

from __future__ import annotations

from datetime import date
from typing import Any

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from accounts.models import Profile
from core.models import Biomarker

from . import ports
from .series import Series, series_for

TREND_MINIMUM_POINTS = 3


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


def _trend(series: Series) -> dict[str, Any]:
    """Contract-shaped trend until the stored TrendRule rules of a5 are in place."""
    start = 0
    for index, point in enumerate(series.points):
        change = point["change"]
        if index and change and (change["laboratory"] or change["method"]):
            start = index
    run = series.points[start:]
    if not run:
        days = None
    else:
        first = date.fromisoformat(run[0]["result"]["date"])
        last = date.fromisoformat(run[-1]["result"]["date"])
        days = (last - first).days
    reason = "insufficient_points" if len(run) < TREND_MINIMUM_POINTS else "no_rule"
    return {
        "status": "not_determinable",
        "reason": reason,
        "points": len(run),
        "points_needed": TREND_MINIMUM_POINTS,
        "days": days,
        "days_needed": None,
        "result": None,
    }


def marker_for(
    user: Any, biomarker: Biomarker, *, today: date | None = None
) -> dict[str, Any]:
    """The Marker answer for one analyte of the signed-in person (M09 a2)."""
    profile = (
        Profile.objects.filter(user=user)
        .only("display_name", "date_of_birth", "sex", "ethnicity")
        .first()
    )
    person = (
        str(profile.display_name) if profile is not None else str(user.username or "")
    )
    born = profile.date_of_birth if profile is not None else None
    series = series_for(
        user,
        biomarker,
        born=born,
        sex=profile.sex if profile is not None else None,
        ancestry=profile.ethnicity if profile is not None else None,
    )
    return {
        "person": person,
        "as_of": (today or timezone.now().date()).isoformat(),
        "loinc_code": biomarker.loinc_code,
        "name": biomarker.name,
        "unit": biomarker.unit.ucum_code,
        "status": series.status,
        "reason": series.reason,
        "points": series.points,
        "not_used": series.not_used,
        "spans": [],
        "trend": _trend(series),
        "signals": [],
        "reasons": [],
    }


class DashboardView(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "dashboard"

    def get(self, request: Request) -> Response:
        return Response(dashboard_for(request.user))


class BiomarkerView(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "dashboard"

    def get(self, request: Request, loinc_code: str) -> Response:
        biomarker = get_object_or_404(
            Biomarker.objects.select_related("unit"), loinc_code=loinc_code
        )
        return Response(marker_for(request.user, biomarker))

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The plan and its setting (M05 design 5). Contract: openspec/contracts/m05/api.json."""

from datetime import date

from django.utils import timezone
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from protocols.therapy_views import _body

from .selectors import chosen_window_days
from .serializers import plan_body, setting_body, stated_window_days
from .services import choose_window_days, plan_for

MAX_DAYS_FROM_TODAY = 1


def _stated_day(raw: str) -> date | None:
    """`YYYY-MM-DD` only: `fromisoformat` also reads 20260131 and 2026-W05-6."""
    try:
        day = date.fromisoformat(raw)
    except ValueError:
        return None
    return day if day.isoformat() == raw else None


def _as_of(request: Request) -> date:
    """The day asked for; without one, the server's UTC date (Q3650)."""
    today = timezone.now().date()
    raw = request.query_params.get("as_of")
    if raw is None:
        return today
    day = _stated_day(raw)
    if day is None:
        raise ValidationError({"as_of": "must be a date as YYYY-MM-DD."})
    if abs((day - today).days) > MAX_DAYS_FROM_TODAY:
        raise ValidationError(
            {"as_of": "must be within one day of the server's date (UTC)."}
        )
    return day


class PlanView(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    """The plan of the signed-in person, computed on request; nothing is stored."""

    http_method_names = ["get", "head", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "planner"

    def get(self, request: Request) -> Response:
        return Response(plan_body(plan_for(request.user, _as_of(request))))


class SettingView(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    """Within how many days the signed-in person groups tests. Nobody else is named."""

    http_method_names = ["get", "put", "head", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "planner"

    def get(self, request: Request) -> Response:
        return Response(setting_body(chosen_window_days(request.user)))

    def put(self, request: Request) -> Response:
        days = stated_window_days(_body(request))
        choose_window_days(request.user, days)
        return Response(setting_body(days))

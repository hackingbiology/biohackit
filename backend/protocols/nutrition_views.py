# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Owner-only nutrition API (M04 TG-h part 1).

No route takes a user or row id: each one reads and writes the rows of the signed-in user
only, so another user's plan or log cannot be addressed. What you have not stored is a 404.
Every route is rate limited per user (scope `nutrition`).
"""

from datetime import date
from typing import Any

from django.http import Http404
from rest_framework import status  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from . import nutrition as services
from .models import NutritionPlan
from .therapy_views import _body, _or_400


def _share(value: Any) -> str | None:
    return None if value is None else format(value, "f")


def _clock(value: Any) -> str | None:
    return None if value is None else value.strftime("%H:%M")


def _plan_data(plan: NutritionPlan) -> dict[str, Any]:
    return {
        "pattern": plan.pattern,
        "window_start": _clock(plan.window_start),
        "window_end": _clock(plan.window_end),
        "carbohydrate_percent": _share(plan.carbohydrate_percent),
        "protein_percent": _share(plan.protein_percent),
        "fat_percent": _share(plan.fat_percent),
        "updated_at": plan.updated_at.isoformat(),
    }


def _query_date(request: Request, field: str) -> date:
    try:
        return date.fromisoformat(request.query_params.get(field, ""))
    except ValueError:
        raise ValidationError({field: "must be a date such as 2026-01-31."})


def _path_date(raw: str) -> date:
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationError({"date": "must be a date such as 2026-01-31."})


class NutritionView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "nutrition"


class NutritionPlanView(NutritionView):
    def get(self, request: Request) -> Response:
        plan = services.plan_of(request.user)
        if plan is None:
            raise Http404
        return Response(_plan_data(plan))

    def put(self, request: Request) -> Response:
        body = _body(request)
        plan = _or_400(lambda: services.save_plan(request.user, body))
        plan.refresh_from_db()
        return Response(_plan_data(plan))


class NutritionAdherenceListView(NutritionView):
    def get(self, request: Request) -> Response:
        first, last = _query_date(request, "from"), _query_date(request, "to")
        days = _or_400(lambda: services.adherence_days(request.user, first, last))
        return Response(
            {"from": first.isoformat(), "to": last.isoformat(), "days": days}
        )


class NutritionAdherenceDayView(NutritionView):
    def get(self, request: Request, day: str) -> Response:
        row = services.adherence_of(request.user, _path_date(day))
        if row is None:
            raise Http404
        return Response(services.adherence_data(row))

    def put(self, request: Request, day: str) -> Response:
        when = _path_date(day)
        body = _body(request)
        row = _or_400(
            lambda: services.set_adherence(
                request.user, when, body.get("state"), body.get("note")
            )
        )
        return Response(services.adherence_data(row))

    def delete(self, request: Request, day: str) -> Response:
        if not services.clear_adherence(request.user, _path_date(day)):
            raise Http404
        return Response(status=status.HTTP_204_NO_CONTENT)


class TdeeView(NutritionView):
    http_method_names = ["get", "head", "options"]

    def get(self, request: Request) -> Response:
        return Response(services.tdee_status(request.user))

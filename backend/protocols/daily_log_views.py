# SPDX-License-Identifier: AGPL-3.0-or-later
"""Owner-only, read-only daily intake schedule (M04 TG-e part 1)."""

from datetime import date

from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from .daily_schedule import daily_intake_schedule


class DailyIntakesView(APIView):
    http_method_names = ["get", "head", "options"]

    def get(self, request: Request) -> Response:
        raw = request.query_params.get("date", "")
        try:
            day = date.fromisoformat(raw)
        except ValueError:
            raise ValidationError({"date": "must be a date such as 2026-01-31."})
        return Response(daily_intake_schedule(request.user, day))

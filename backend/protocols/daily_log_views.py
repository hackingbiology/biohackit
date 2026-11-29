# SPDX-License-Identifier: AGPL-3.0-or-later
"""Owner-only, read-only daily log: due intakes and due therapy sessions (M04 TG-e)."""

from datetime import date

from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from .daily_schedule import daily_intake_schedule
from .therapy_schedule import due_therapy_sessions, page_payload
from .therapy_views import TherapySessionPagination

RANGE_HINT = "Give either date, or both from and to."


def _date(request: Request, field: str) -> date:
    try:
        return date.fromisoformat(request.query_params.get(field, ""))
    except ValueError:
        raise ValidationError({field: "must be a date such as 2026-01-31."})


def _range(request: Request) -> tuple[date, date]:
    """One day (`date`) or a range (`from` and `to`); a mix of the two is refused."""
    params = request.query_params
    has_range = "from" in params or "to" in params
    if has_range == ("date" in params):
        raise ValidationError({"detail": RANGE_HINT})
    if has_range:
        return _date(request, "from"), _date(request, "to")
    day = _date(request, "date")
    return day, day


class DailyIntakesView(APIView):
    http_method_names = ["get", "head", "options"]

    def get(self, request: Request) -> Response:
        return Response(daily_intake_schedule(request.user, _date(request, "date")))


class DailyTherapySessionsView(APIView):
    """One page of due sessions per request, rate limited per user (Q376)."""

    http_method_names = ["get", "head", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "daily_therapy_sessions"

    def get(self, request: Request) -> Response:
        first, last = _range(request)
        try:
            events = due_therapy_sessions(request.user, first, last)
        except ValueError as error:
            raise ValidationError({"detail": str(error)})
        paginator = TherapySessionPagination()
        page = paginator.paginate_queryset(events, request, view=self)
        return Response(
            {
                "from": first.isoformat(),
                "to": last.isoformat(),
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
                **page_payload(page),
            }
        )

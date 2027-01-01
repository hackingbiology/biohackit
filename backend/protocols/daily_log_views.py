# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Owner-only daily log: the due intakes with their marks, and the due therapy sessions
(M04 TG-e, M05 a4 and a5)."""

from datetime import date
from typing import Any

from django.http import Http404
from rest_framework import status  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from .daily_schedule import daily_intake_schedule
from .due_intakes import (
    AlreadyMarkedError,
    IntakeAddress,
    change_mark,
    clear_intake,
    mark_intake,
)
from .models import IntakeEvent
from .nutrition_views import _path_date
from .therapy_schedule import due_therapy_sessions, page_payload
from .therapy_views import TherapySessionPagination, _body, _or_400
from .today import today_items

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


class TodayView(APIView):
    """Everything due on one date for the signed-in user; read-only."""

    http_method_names = ["get", "head", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "daily_today"

    def get(self, request: Request) -> Response:
        return Response(today_items(request.user, _date(request, "date")))


def _mark_body(request: Request) -> dict[str, Any]:
    body = _body(request)
    unknown = sorted(k for k in body if k not in ("state", "amount", "unit"))
    if unknown:
        raise ValidationError({"detail": f"unknown key: {unknown[0]}"})
    return body


def _state_data(event: IntakeEvent) -> dict[str, Any]:
    amount = event.entered_amount
    return {
        "id": event.pk,
        "state": event.state,
        "amount": None if amount is None else str(amount),
        "unit": event.entered_unit,
    }


class IntakeMarkView(APIView):
    """Mark or clear one intake by its address; one that is neither due nor marked, or is
    of another person, is a 404. Marking one that is already marked under another version
    of the day is a 409 with the address of that mark."""

    http_method_names = ["put", "delete", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "intake_state"

    def put(self, request: Request, day: str, **names: int) -> Response:
        address = IntakeAddress(day=_path_date(day), **names)
        body = _mark_body(request)
        try:
            event = _or_400(
                lambda: mark_intake(
                    request.user,
                    address,
                    body.get("state"),
                    body.get("amount"),
                    body.get("unit"),
                )
            )
        except AlreadyMarkedError as error:
            return Response(
                {"detail": str(error), "mark_url": error.address.url},
                status=status.HTTP_409_CONFLICT,
            )
        except LookupError:
            raise Http404
        return Response(_state_data(event))

    def delete(self, request: Request, day: str, **names: int) -> Response:
        address = IntakeAddress(day=_path_date(day), **names)
        try:
            _or_400(lambda: clear_intake(request.user, address))
        except LookupError:
            raise Http404
        return Response(status=status.HTTP_204_NO_CONTENT)


class IntakeStateView(APIView):
    """Change one stored mark; an intake without a mark, or another user's, is a 404."""

    http_method_names = ["post", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "intake_state"

    def post(self, request: Request, pk: int) -> Response:
        body = _mark_body(request)
        try:
            event = _or_400(
                lambda: change_mark(
                    request.user,
                    pk,
                    body.get("state"),
                    body.get("amount"),
                    body.get("unit"),
                )
            )
        except LookupError:
            raise Http404
        return Response(_state_data(event))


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

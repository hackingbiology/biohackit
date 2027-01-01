# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Owner-only daily log: the due intakes with their marks, and the due therapy sessions
(M04 TG-e, M05 a4 and a5)."""

from datetime import date, datetime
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
    clear_group,
    clear_intake,
    mark_group,
    mark_intake,
)
from .models import IntakeEvent
from .nutrition_views import _path_date
from .therapy_schedule import due_therapy_sessions, page_payload
from .therapy_views import TherapySessionPagination, _body, _or_400
from .today import today_items

MAX_GROUP = 500  # intakes in one group action (Q4074)
ITEM_KEYS = ("protocol", "version", "key", "occurrence")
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


def _only_keys(value: Any, keys: tuple[str, ...], what: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValidationError({"detail": f"{what} must hold exactly {', '.join(keys)}"})
    return value


def _group_address(day: date, raw: Any) -> IntakeAddress:
    item = _only_keys(raw, ITEM_KEYS, "each item")
    # `type`, because true and false are integers in Python.
    if any(type(number) is not int for number in item.values()):
        raise ValidationError({"detail": "each value of an item must be an integer"})
    return IntakeAddress(day=day, **item)


def _group_of(body: dict[str, Any]) -> tuple[date, list[IntakeAddress]]:
    raw_day, items = body["date"], body["items"]
    day = _path_date(raw_day if isinstance(raw_day, str) else "")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_GROUP:
        raise ValidationError({"detail": f"items must be a list of 1 to {MAX_GROUP}"})
    addresses = [_group_address(day, item) for item in items]
    if len(set(addresses)) < len(addresses):
        raise ValidationError({"detail": "an intake is in the list twice"})
    return day, addresses


def _moment(raw: Any) -> datetime:
    refusal = ValidationError({"marked_at": "must be the marked_at of the answer."})
    # `fromisoformat` reads a text that ends with NUL as if the NUL were not there.
    if not isinstance(raw, str) or "\x00" in raw:
        raise refusal
    try:
        moment = datetime.fromisoformat(raw)
    except ValueError:
        raise refusal
    if moment.tzinfo is None:
        raise refusal
    return moment


def _group_items(addresses: list[IntakeAddress]) -> list[dict[str, int]]:
    return [{key: getattr(one, key) for key in ITEM_KEYS} for one in addresses]


class IntakeGroupView(APIView):
    """Mark several intakes of one day as done with one action, and undo it. The body of
    DELETE is the answer of POST: its `marked_at` tells the marks of that action from the
    others. An item that is neither due nor marked, or is of another person, is a 404 and
    nothing is changed."""

    http_method_names = ["post", "delete", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "intake_state"

    def post(self, request: Request) -> Response:
        body = _only_keys(_body(request), ("date", "items"), "the body")
        day, addresses = _group_of(body)
        try:
            marked_at, marked = _or_400(
                lambda: mark_group(request.user, day, addresses)
            )
        except LookupError:
            raise Http404
        return Response(
            {
                "date": day.isoformat(),
                "marked_at": None if marked_at is None else marked_at.isoformat(),
                "items": _group_items(marked),
            }
        )

    def delete(self, request: Request) -> Response:
        keys = ("date", "marked_at", "items")
        body = _only_keys(_body(request), keys, "the body")
        day, addresses = _group_of(body)
        marked_at = _moment(body["marked_at"])
        try:
            cleared = _or_400(
                lambda: clear_group(request.user, day, addresses, marked_at)
            )
        except LookupError:
            raise Http404
        return Response({"date": day.isoformat(), "items": _group_items(cleared)})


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

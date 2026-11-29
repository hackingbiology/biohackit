# SPDX-License-Identifier: AGPL-3.0-or-later
"""Owner-only therapy API (M04 TG-g). Another user's type, therapy or session is a 404."""

from collections.abc import Callable
from datetime import date
from typing import Any

from django.shortcuts import get_object_or_404
from rest_framework import status  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.pagination import PageNumberPagination  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import (  # type: ignore[import-untyped]  # DRF ships no stubs
    BaseThrottle,
    ScopedRateThrottle,
)
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from core.cadence import Cadence

from . import therapy as services
from .models import Therapy, TherapySessionEvent, TherapyType


def _body(request: Request) -> dict[str, Any]:
    if not isinstance(request.data, dict):
        raise ValidationError({"detail": "The body must be a JSON object."})
    return dict(request.data)


def _or_400[T](action: Callable[[], T]) -> T:
    try:
        return action()
    except ValueError as error:
        raise ValidationError({"detail": str(error)})


def _date(body: dict[str, Any], field: str) -> date:
    raw = body.get(field)
    try:
        return date.fromisoformat(raw if isinstance(raw, str) else "")
    except ValueError:
        raise ValidationError({field: "must be a date such as 2026-01-31."})


def _type_data(therapy_type: TherapyType) -> dict[str, Any]:
    return {
        "id": therapy_type.pk,
        "name": therapy_type.name,
        "parameters": [
            {"name": p.name, "unit": p.unit} for p in therapy_type.parameters.all()
        ],
    }


def _therapy_data(therapy: Therapy) -> dict[str, Any]:
    return {
        "id": therapy.pk,
        "therapy_type": therapy.therapy_type_id,
        "therapy_type_name": therapy.therapy_type.name,
        "cadence": therapy.cadence,
        "start_date": therapy.start_date.isoformat(),
        "values": [
            {
                "parameter": v.parameter.name,
                "value": format(v.value.normalize(), "f"),
                "unit": v.unit,
            }
            for v in therapy.values.all()
        ],
    }


def _session_data(event: TherapySessionEvent) -> dict[str, Any]:
    return {
        "id": event.pk,
        "therapy": event.therapy_id,
        "due_date": event.due_date.isoformat(),
        "occurrence_index": event.occurrence_index,
        "state": event.state,
        "state_set_at": event.state_set_at.isoformat() if event.state_set_at else None,
    }


def _my_therapies(request: Request) -> Any:
    return (
        Therapy.objects.filter(owner=request.user)
        .select_related("therapy_type")
        .prefetch_related("values__parameter")
    )


class TherapyTypeListCreateView(APIView):
    def get(self, request: Request) -> Response:
        types = TherapyType.objects.filter(owner=request.user).prefetch_related(
            "parameters"
        )
        return Response([_type_data(t) for t in types])

    def post(self, request: Request) -> Response:
        body = _body(request)
        created = _or_400(
            lambda: services.create_therapy_type(
                request.user, body.get("name"), body.get("parameters", [])
            )
        )
        return Response(_type_data(created), status=status.HTTP_201_CREATED)


class TherapyListCreateView(APIView):
    def get(self, request: Request) -> Response:
        return Response([_therapy_data(t) for t in _my_therapies(request)])

    def post(self, request: Request) -> Response:
        body = _body(request)
        start = _date(body, "start_date")
        type_id = body.get("therapy_type")
        if isinstance(type_id, bool) or not isinstance(type_id, int):
            raise ValidationError({"therapy_type": "must be the id of a therapy type."})
        therapy_type = TherapyType.objects.filter(
            pk=type_id, owner=request.user
        ).first()
        if therapy_type is None:
            raise ValidationError({"therapy_type": "is not one of your therapy types."})
        therapy = _or_400(
            lambda: services.configure_therapy(
                request.user,
                therapy_type,
                Cadence.from_dict(body.get("cadence")),  # type: ignore[arg-type]
                start,
                body.get("values", []),
            )
        )
        return Response(_therapy_data(therapy), status=status.HTTP_201_CREATED)


class TherapyDetailView(APIView):
    def get(self, request: Request, pk: int) -> Response:
        return Response(_therapy_data(get_object_or_404(_my_therapies(request), pk=pk)))


class TherapySessionPagination(PageNumberPagination):  # type: ignore[misc]  # base is Any: DRF untyped
    page_size = 100
    page_size_query_param = "page_size"
    max_page_size = 500


class TherapySessionsView(APIView):
    """GET lists the stored sessions, one page at a time; POST creates the missing ones of a window, pending.

    POST writes rows, so it is rate limited per user (scope `therapy_sessions`, Q210).
    """

    throttle_scope = "therapy_sessions"

    def get_throttles(self) -> list[BaseThrottle]:
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    def get(self, request: Request, pk: int) -> Response:
        therapy = get_object_or_404(Therapy, pk=pk, owner=request.user)
        paginator = TherapySessionPagination()
        page = paginator.paginate_queryset(
            therapy.session_events.all(), request, view=self
        )
        return paginator.get_paginated_response([_session_data(e) for e in page])

    def post(self, request: Request, pk: int) -> Response:
        therapy = get_object_or_404(Therapy, pk=pk, owner=request.user)
        body = _body(request)
        window = (_date(body, "from"), _date(body, "to"))
        events = _or_400(lambda: services.generate_therapy_sessions(therapy, *window))
        return Response([_session_data(e) for e in events])


class TherapySessionStateView(APIView):
    def post(self, request: Request, pk: int) -> Response:
        event = get_object_or_404(TherapySessionEvent, pk=pk, owner=request.user)
        state = _body(request).get("state")
        updated = _or_400(
            lambda: services.set_session_state(event, request.user, state)
        )
        return Response(_session_data(updated))

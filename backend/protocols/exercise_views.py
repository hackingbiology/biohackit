# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Owner-only exercise API (M04 TG-j part 1).

No route takes a user or row id: each one reads and writes the rows of the signed-in user
only, so another user's profile or session cannot be addressed. What you have not declared
or planned is a 404. Every route is rate limited per user (scope `exercise`).
"""

from django.http import Http404
from rest_framework import status  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from core.cadence import MAX_TIMES_PER_DAY

from . import exercise as services
from .daily_log_views import _range
from .nutrition_views import _path_date
from .therapy_views import _body, _or_400


def _key(day: str, kind: str, occurrence: int) -> services.SessionKey:
    """The session a path names; a kind or occurrence that cannot exist is a 404."""
    if kind not in services.KINDS or not 1 <= occurrence <= MAX_TIMES_PER_DAY:
        raise Http404
    return _path_date(day), kind, occurrence


class ExerciseView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "exercise"


class ExerciseProfileView(ExerciseView):
    def get(self, request: Request) -> Response:
        profile = services.profile_of(request.user)
        if profile is None:
            raise Http404
        return Response(services.profile_data(profile))

    def put(self, request: Request) -> Response:
        body = _body(request)
        profile = _or_400(lambda: services.save_profile(request.user, body))
        return Response(services.profile_data(profile))


class ExerciseSessionListView(ExerciseView):
    def get(self, request: Request) -> Response:
        first, last = _range(request)
        sessions = _or_400(lambda: services.due_sessions(request.user, first, last))
        return Response(
            {"from": first.isoformat(), "to": last.isoformat(), "sessions": sessions}
        )


class ExerciseSessionView(ExerciseView):
    def get(self, request: Request, day: str, kind: str, occurrence: int) -> Response:
        session = services.session_of(request.user, _key(day, kind, occurrence))
        if session is None:
            raise Http404
        return Response(session)

    def put(self, request: Request, day: str, kind: str, occurrence: int) -> Response:
        key = _key(day, kind, occurrence)
        body = _body(request)
        unknown = sorted(name for name in body if name not in ("state", "note"))
        if unknown:
            raise ValidationError({"detail": f"unknown key: {unknown[0]}"})
        try:
            row = _or_400(
                lambda: services.set_session_state(
                    request.user, key, body.get("state"), body.get("note")
                )
            )
        except LookupError:
            raise Http404
        return Response(services.session_data(row))

    def delete(
        self, request: Request, day: str, kind: str, occurrence: int
    ) -> Response:
        if not services.clear_session(request.user, _key(day, kind, occurrence)):
            raise Http404
        return Response(status=status.HTTP_204_NO_CONTENT)

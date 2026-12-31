# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Draft API (contract: openspec/contracts/drafts/api.json). Codes only, no sentences."""

from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from rest_framework import status  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.permissions import IsAuthenticated  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

from . import services
from .models import Draft, DraftLine
from .parsing import DraftError, read_object


def _line_data(line: DraftLine) -> dict[str, Any]:
    substance, biomarker = line.substance, line.biomarker
    return {
        "id": line.pk,
        "kind": line.kind,
        "parent": line.parent_id,
        "values": line.values,
        "original": line.original,
        "origin": line.origin or None,
        "substance": (
            {"id": substance.pk, "name": substance.name} if substance else None
        ),
        "biomarker": (
            {"loinc_code": biomarker.loinc_code, "name": biomarker.name}
            if biomarker
            else None
        ),
        "warnings": line.warnings,
        "corrected_at": line.corrected_at.isoformat() if line.corrected_at else None,
    }


def _summary_data(draft: Draft) -> dict[str, Any]:
    return {
        "id": draft.pk,
        "state": "expired" if draft.is_expired() else "open",
        "version": draft.version,
        "created_at": draft.created_at.isoformat(),
        "expires_at": draft.expires_at.isoformat(),
        "line_count": draft.line_count,
        "warning_count": draft.warning_count,
    }


def _draft_data(draft: Draft) -> dict[str, Any]:
    lines = list(draft.lines.select_related("substance", "biomarker"))
    return {
        **_summary_data(draft),
        "missing": draft.missing,
        "lines": [_line_data(line) for line in lines],
    }


class _DraftBase(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "drafts"

    def owned(self, request: Request) -> QuerySet[Draft]:
        return Draft.objects.filter(owner=request.user)

    def handle_exception(self, exc: Exception) -> Response:
        if isinstance(exc, DraftError):
            body = {"code": exc.code, "path": exc.path}
            return Response(body, status=status.HTTP_400_BAD_REQUEST)
        if isinstance(exc, services.DraftConflictError):
            return Response({"code": exc.code}, status=status.HTTP_409_CONFLICT)
        return super().handle_exception(exc)


class DraftListCreateView(_DraftBase):
    def get(self, request: Request) -> Response:
        drafts = self.owned(request).defer("missing")[: services.MAX_DRAFTS]
        return Response([_summary_data(draft) for draft in drafts])

    def post(self, request: Request) -> Response:
        body = read_object(request.data, "", {"block"})
        draft, created = services.create_draft(request.user, body.get("block"))
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(_draft_data(draft), status=code)


class DraftDetailView(_DraftBase):
    def get(self, request: Request, draft_id: int) -> Response:
        return Response(
            _draft_data(get_object_or_404(self.owned(request), pk=draft_id))
        )

    def delete(self, request: Request, draft_id: int) -> Response:
        get_object_or_404(self.owned(request), pk=draft_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DraftLineView(_DraftBase):
    def patch(self, request: Request, draft_id: int, line_id: int) -> Response:
        draft = get_object_or_404(self.owned(request), pk=draft_id)
        line = get_object_or_404(DraftLine, pk=line_id, draft=draft)
        services.correct_line(draft, line, request.data)
        return Response(_draft_data(draft))

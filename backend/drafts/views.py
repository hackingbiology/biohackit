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

from core.models import Biomarker

from . import confirm, services
from .models import Confirmation, Draft, DraftLine, Receipt
from .parsing import DraftError, read_object


def _confirmation_data(confirmation: Confirmation) -> dict[str, Any]:
    return {
        "id": confirmation.pk,
        "confirmed_at": confirmation.confirmed_at.isoformat(),
        "undo_until": confirmation.undo_until.isoformat(),
    }


def _receipt_data(receipt: Receipt | None) -> dict[str, Any] | None:
    if receipt is None:
        return None
    return {
        **_confirmation_data(receipt.confirmation),
        "lab_report": receipt.result.report_id,
        "lab_result": receipt.result_id,
    }


def _marker_data(biomarker: Biomarker) -> dict[str, Any]:
    return {"loinc_code": biomarker.loinc_code, "name": biomarker.name}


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
        "biomarker": _marker_data(biomarker) if biomarker else None,
        "warnings": line.warnings,
        "corrected_at": line.corrected_at.isoformat() if line.corrected_at else None,
        "confirmation": _receipt_data(getattr(line, "receipt", None)),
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
    lines = draft.lines.select_related(
        "substance", "biomarker", "receipt__confirmation", "receipt__result"
    )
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
        if isinstance(exc, confirm.LinesBlockedError):
            blocked = {"code": "lines_blocked", "lines": exc.lines}
            return Response(blocked, status=status.HTTP_400_BAD_REQUEST)
        if isinstance(exc, confirm.AlreadyInRecordError):
            there = {
                "code": "already_in_record",
                "duplicates": exc.duplicates,
                "same_day": exc.same_day,
            }
            return Response(there, status=status.HTTP_409_CONFLICT)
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


class MarkerListView(_DraftBase):
    def get(self, request: Request) -> Response:
        markers = Biomarker.objects.order_by("name", "loinc_code")
        return Response([_marker_data(marker) for marker in markers])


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


class DraftConfirmView(_DraftBase):
    def post(self, request: Request, draft_id: int) -> Response:
        draft = get_object_or_404(self.owned(request), pk=draft_id)
        done = confirm.confirm(draft, request.data)
        body = {
            "confirmation": {
                **_confirmation_data(done.confirmation),
                "lab_reports": done.lab_reports,
            },
            "same_day": done.same_day,
            "draft": _draft_data(draft),
        }
        return Response(body, status=status.HTTP_201_CREATED)


class ConfirmationUndoView(_DraftBase):
    def post(self, request: Request, confirmation_id: int) -> Response:
        lab_reports, draft = confirm.undo(request.user.pk, confirmation_id)
        shown = _draft_data(draft) if draft else None
        return Response({"lab_reports": lab_reports, "draft": shown})

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read-only status of the optional services (x04 d3).

Values come from settings only; no host, key or path is ever returned. There are no AI
or OCR features in the backend yet, so both are reported as not configured.
"""

from typing import Literal, TypedDict

from django.conf import settings
from rest_framework.permissions import IsAuthenticated  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.request import Request  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.response import Response  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.views import APIView  # type: ignore[import-untyped]  # DRF ships no stubs

MailKind = Literal["file", "console", "smtp", "other"]
_MAIL_KINDS: dict[str, MailKind] = {
    "filebased": "file",
    "console": "console",
    "smtp": "smtp",
}


class ServicesStatus(TypedDict):
    email: MailKind
    ai: Literal["not_configured"]
    ocr: Literal["not_configured"]


def mail_kind(backend: str) -> MailKind:
    """Classify a Django e-mail backend path as file, console, smtp or other."""
    parts = backend.split(".")
    module = parts[-2] if len(parts) >= 2 else ""
    return _MAIL_KINDS.get(module, "other")


def services_status() -> ServicesStatus:
    return {
        "email": mail_kind(settings.EMAIL_BACKEND),
        "ai": "not_configured",
        "ocr": "not_configured",
    }


class ServicesStatusView(APIView):
    """GET /api/services/: which optional services are configured (signed-in users)."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(services_status())

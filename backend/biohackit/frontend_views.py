# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) HackingBiology 2026 — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Serve a Next.js static export (``out/``) on the API origin (x04 c2).

Resolution order for a request path: the file itself, ``<path>.html``,
``<path>/index.html``, the dynamic report shell, then ``404.html`` with status 404.
"""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.views.decorators.http import require_http_methods

# Prefixes that belong to Django and are never answered by the export.
BACKEND_PREFIX_PATTERN = r"(?:admin|accounts|_allauth|api|static)(?:/|$)"

_REPORT_PATH = re.compile(r"^labs/reports/([^/]+?)(\.txt)?$")
_REPORT_SHELL = "labs/reports/shell"
_DEMO_PATH = re.compile(r"^demo(?:\.html|\.txt)?(?:/.*)?$")
_IMMUTABLE = "public, max-age=31536000, immutable"


def _inside(root: Path, candidate: Path) -> Path | None:
    """The resolved file if it is a regular file under ``root``, else None."""
    try:
        resolved = candidate.resolve()
    except (OSError, RuntimeError):
        return None
    if resolved.is_file() and resolved.is_relative_to(root):
        return resolved
    return None


def _candidates(path: str) -> list[str]:
    if path == "":
        return ["index.html"]
    found = [path, f"{path}.html", f"{path}/index.html"]
    report = _REPORT_PATH.match(path)
    if report:
        # Next's RSC payload request (<route>.txt) needs the shell payload, not HTML.
        found.append(f"{_REPORT_SHELL}{'.txt' if report.group(2) else '.html'}")
    return found


def _respond(file: Path, status: int, request: HttpRequest) -> HttpResponse:
    content_type, _ = mimetypes.guess_type(file.name)
    response = FileResponse(
        file.open("rb"),
        content_type=content_type or "application/octet-stream",
        status=status,
    )
    if request.path.startswith("/_next/static/") and status == 200:
        response["Cache-Control"] = _IMMUTABLE
    return response


def _not_found(root: Path, request: HttpRequest) -> HttpResponse:
    page = _inside(root, root / "404.html")
    if page is None:
        raise Http404
    return _respond(page, 404, request)


@require_http_methods(["GET", "HEAD"])
def serve_frontend(request: HttpRequest, path: str) -> HttpResponse:
    root = Path(settings.BIOHACKIT_FRONTEND_DIR).resolve()
    relative = path.strip("/")
    if ".." in relative.split("/") or "\\" in relative or "\0" in relative:
        raise Http404
    if _DEMO_PATH.match(relative) and not settings.BIOHACKIT_DEMO_MODE:
        return _not_found(root, request)  # x05: no demo page on a real instance
    for name in _candidates(relative):
        file = _inside(root, root / name)
        if file is not None:
            return _respond(file, 200, request)
    return _not_found(root, request)

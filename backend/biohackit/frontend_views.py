# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Serve a Next.js static export (``out/``) on the API origin (x04 c2).

Resolution order for a request path: the file itself, ``<path>.html``,
``<path>/index.html``, the pre-rendered shell of a dynamic route, then ``404.html`` with status 404.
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

# Every dynamic route of ``frontend/src/app`` (a ``[param]`` folder), as its app path. Each
# is pre-rendered once with the placeholder ``shell`` and answered by that page for any id.
# A guard test fails when a ``[param]`` page is missing here.
DYNAMIC_ROUTES: tuple[str, ...] = (
    "catalog/[slug]",
    "labs/reports/[id]",
    "protocols/[id]",
    "protocols/[id]/diff",
)
_PARAM_SEGMENT = re.compile(r"^\[[^/\]]+\]$")


def _route_pattern(route: str) -> re.Pattern[str]:
    parts = [
        "[^/]+?" if _PARAM_SEGMENT.match(part) else re.escape(part)
        for part in route.split("/")
    ]
    # Next's RSC payload request (<route>.txt) needs the shell payload, not HTML.
    return re.compile("^" + "/".join(parts) + r"(\.txt)?$")


def _shell(route: str) -> str:
    return "/".join("shell" if _PARAM_SEGMENT.match(p) else p for p in route.split("/"))


_SHELLS: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (_route_pattern(route), _shell(route)) for route in DYNAMIC_ROUTES
)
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
    for pattern, shell in _SHELLS:
        match = pattern.match(path)
        if match:
            found.append(f"{shell}{'.txt' if match.group(1) else '.html'}")
            break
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

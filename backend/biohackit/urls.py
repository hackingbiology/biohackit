# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from biohackit.frontend_views import BACKEND_PREFIX_PATTERN, serve_frontend

urlpatterns = [
    # allauth routes only the third-party callbacks here when HEADLESS_ONLY is on.
    path("accounts/", include("allauth.urls")),
    path("_allauth/", include("allauth.headless.urls")),
    # Auth and app API routes are added in TG2/TG3 as the apps are created.
    # Placeholder so that /api/ returns a 404 rather than a 500 on boot.
    path("api/", include("biohackit.api_urls")),
]

if not settings.BIOHACKIT_HIDE_SERVER_PAGES:
    urlpatterns.insert(0, path("admin/", admin.site.urls))

if settings.BIOHACKIT_FRONTEND_DIR:
    # Last, and never for a backend prefix: the exported UI shares the API origin.
    urlpatterns.append(
        re_path(rf"^(?!{BACKEND_PREFIX_PATTERN})(?P<path>.*)$", serve_frontend)
    )

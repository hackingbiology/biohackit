# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html


# Auth and resource endpoints are registered here by each app as they are
# built (TG2 adds accounts/auth, TG3 adds domain stubs, etc.).
from django.urls import include, path

from core.services_status import ServicesStatusView

urlpatterns: list = [
    path("", include("accounts.urls")),
    path("terminology/", include("terminology.urls")),
    path("services/", ServicesStatusView.as_view()),
    path("labs/", include("core.urls")),
    path("protocols/", include("protocols.urls")),
    path("dashboard/", include("dashboards.urls")),
    path("daily-log/", include("protocols.daily_log_urls")),
    path("public/protocols/", include("protocols.public_urls")),
    path("substances/", include("substances.urls")),
    path("catalog/", include("catalog.urls")),
    path("drafts/", include("drafts.urls")),
    path("planner/", include("planning.urls")),
]

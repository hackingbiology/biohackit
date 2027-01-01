# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path

from . import daily_log_views

urlpatterns = [
    path("today/", daily_log_views.TodayView.as_view()),
    path("intakes/", daily_log_views.DailyIntakesView.as_view()),
    path("intakes/bulk/", daily_log_views.IntakeGroupView.as_view()),
    path("intakes/<int:pk>/state/", daily_log_views.IntakeStateView.as_view()),
    path(
        "intakes/<int:protocol>/<int:version>/<int:key>/<str:day>/<int:occurrence>/",
        daily_log_views.IntakeMarkView.as_view(),
    ),
    path("therapy-sessions/", daily_log_views.DailyTherapySessionsView.as_view()),
]

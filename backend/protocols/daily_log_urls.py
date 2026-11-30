# SPDX-License-Identifier: AGPL-3.0-or-later
from django.urls import path

from . import daily_log_views

urlpatterns = [
    path("today/", daily_log_views.TodayView.as_view()),
    path("intakes/", daily_log_views.DailyIntakesView.as_view()),
    path("intakes/<int:pk>/state/", daily_log_views.IntakeStateView.as_view()),
    path("therapy-sessions/", daily_log_views.DailyTherapySessionsView.as_view()),
]

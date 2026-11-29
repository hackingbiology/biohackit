# SPDX-License-Identifier: AGPL-3.0-or-later
from django.urls import path

from . import daily_log_views

urlpatterns = [
    path("intakes/", daily_log_views.DailyIntakesView.as_view()),
    path("therapy-sessions/", daily_log_views.DailyTherapySessionsView.as_view()),
]

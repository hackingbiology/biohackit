# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path

from . import views

urlpatterns = [
    path("", views.PublicProtocolListView.as_view()),
    path("<int:pk>/", views.PublicProtocolDetailView.as_view()),
]

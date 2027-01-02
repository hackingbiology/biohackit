# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path

from . import views

urlpatterns = [
    path("", views.DraftListCreateView.as_view()),
    path("markers/", views.MarkerListView.as_view()),
    path("<int:draft_id>/", views.DraftDetailView.as_view()),
    path("<int:draft_id>/lines/<int:line_id>/", views.DraftLineView.as_view()),
    path("<int:draft_id>/confirm/", views.DraftConfirmView.as_view()),
    path(
        "confirmations/<int:confirmation_id>/undo/",
        views.ConfirmationUndoView.as_view(),
    ),
]

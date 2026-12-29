# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path

from . import views

urlpatterns = [
    path("", views.OverviewView.as_view()),
    path("code-review/", views.CodeReviewView.as_view()),
    path("entries/", views.EntryListView.as_view()),
    path("entries/<str:slug>/", views.EntryView.as_view()),
    path("entries/<str:slug>/versions/", views.VersionListView.as_view()),
    path("entries/<str:slug>/versions/<int:number>/", views.EntryView.as_view()),
    path("findings/", views.FindingListView.as_view()),
    path("markers/", views.MarkerListView.as_view()),
    path("studies/<int:pk>/", views.StudyView.as_view()),
]

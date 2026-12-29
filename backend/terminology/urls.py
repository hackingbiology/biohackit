# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path

from . import views

urlpatterns = [
    path("loinc/", views.LoincSearchView.as_view()),
    path("biomarkers/<str:loinc_code>/ranges/", views.BiomarkerRangesView.as_view()),
]

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path

from . import exercise_views, nutrition_views, therapy_views, views

urlpatterns = [
    path("therapy-types/", therapy_views.TherapyTypeListCreateView.as_view()),
    path("therapies/", therapy_views.TherapyListCreateView.as_view()),
    path("therapies/<int:pk>/", therapy_views.TherapyDetailView.as_view()),
    path("therapies/<int:pk>/sessions/", therapy_views.TherapySessionsView.as_view()),
    path(
        "therapy-sessions/<int:pk>/state/",
        therapy_views.TherapySessionStateView.as_view(),
    ),
    path("nutrition/plan/", nutrition_views.NutritionPlanView.as_view()),
    path("nutrition/adherence/", nutrition_views.NutritionAdherenceListView.as_view()),
    path(
        "nutrition/adherence/<str:day>/",
        nutrition_views.NutritionAdherenceDayView.as_view(),
    ),
    path("nutrition/tdee/", nutrition_views.TdeeView.as_view()),
    path("exercise/profile/", exercise_views.ExerciseProfileView.as_view()),
    path("exercise/sessions/", exercise_views.ExerciseSessionListView.as_view()),
    path(
        "exercise/sessions/<str:day>/<str:kind>/<int:occurrence>/",
        exercise_views.ExerciseSessionView.as_view(),
    ),
    path("", views.ProtocolListCreateView.as_view()),
    path("taking/", views.TakingView.as_view()),
    path("<int:pk>/", views.ProtocolDetailView.as_view()),
    path("<int:pk>/versions/", views.VersionListView.as_view()),
    path("<int:pk>/versions/<int:number>/", views.VersionDetailView.as_view()),
    path("<int:pk>/ingredient-totals/", views.IngredientTotalsView.as_view()),
    path("<int:pk>/publish/", views.PublishView.as_view()),
    path("<int:pk>/unpublish/", views.UnpublishView.as_view()),
    path("<int:pk>/fork/", views.ForkView.as_view()),
    path("<int:pk>/diff/", views.DiffView.as_view()),
]

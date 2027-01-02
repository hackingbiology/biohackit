# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/token/", TokenObtainPairView.as_view()),
    path("auth/token/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("auth/me/erase/", views.EraseAccountView.as_view()),
    path("me/username", views.UsernameView.as_view()),
    path("me/about", views.AboutMeView.as_view()),
    path("demo/personas", views.DemoPersonasView.as_view()),
    path("demo/login", views.DemoLoginView.as_view()),
    path("profiles/<slug:display_name>/", views.PublicProfileView.as_view()),
]

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from allauth.socialaccount.models import SocialAccount
from django.conf import settings
from django.contrib.auth import login
from django.db import IntegrityError, transaction
from django.http import Http404
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .about import AboutError, about_data, change_about
from .models import Profile, User
from .serializers import MeSerializer, ProfileSerializer, RegisterSerializer
from .usernames import MESSAGES, unique_username, username_problem
from .visibility import public_owners


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    def post(self, request):
        if settings.BIOHACKIT_DEMO_MODE:
            return Response(
                {"detail": "Sign-up is closed on the demo."},
                status=status.HTTP_403_FORBIDDEN,
            )
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        return Response(MeSerializer(user).data, status=status.HTTP_201_CREATED)


class DemoPersonasView(APIView):
    """Demo users for the /demo page; 404 unless demo mode is on. No e-mail field."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request):
        if not settings.BIOHACKIT_DEMO_MODE:
            raise Http404
        users = User.objects.filter(is_demo=True).select_related("profile")
        return Response(
            [
                {
                    "display_name": u.profile.display_name,
                    "username": u.username,
                    "password": settings.BIOHACKIT_DEMO_PASSWORD,
                }
                for u in users.order_by("pk")
                if hasattr(u, "profile") and u.username
            ]
        )


class DemoLoginView(APIView):
    """Demo sign-in by username and password (demo users only); 404 outside demo mode.

    The browser session it starts is the one allauth's session check reads."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def post(self, request):
        if not settings.BIOHACKIT_DEMO_MODE:
            raise Http404
        username = request.data.get("username")
        password = request.data.get("password")
        user = (
            User.objects.filter(is_demo=True, username__iexact=username).first()
            if isinstance(username, str) and username
            else None
        )
        if user is None or not user.check_password(str(password)) or not user.is_active:
            return Response(
                {"detail": "Wrong username or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        get_token(request)  # sets the csrftoken cookie the app sends back
        return Response({"is_authenticated": True})


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)


def social_handle_suggestion(user: User) -> str | None:
    """A free username from the user's social sign-in handle, if they have one."""
    for account in SocialAccount.objects.filter(user=user).order_by("pk"):
        handle = account.extra_data.get("username")
        if isinstance(handle, str) and handle:
            return unique_username(handle, user=user)
    return None


class UsernameView(APIView):
    """The signed-in user's username: read it (with a suggestion while unset) or change it."""

    def get(self, request):
        user = request.user
        return Response(
            {
                "username": user.username,
                "suggestion": None if user.username else social_handle_suggestion(user),
            }
        )

    def patch(self, request):
        if settings.BIOHACKIT_DEMO_MODE and request.user.is_demo:
            return Response(
                {"detail": "The demo accounts are shared and cannot be changed."},
                status=status.HTTP_403_FORBIDDEN,
            )
        value = request.data.get("username")
        value = value.strip() if isinstance(value, str) else ""
        problem = username_problem(value, user=request.user)
        if problem is None:
            request.user.username = value
            try:
                with transaction.atomic():
                    request.user.save(update_fields=["username", "updated_at"])
            except IntegrityError:  # someone took it between the check and the save
                problem = "taken"
        if problem is not None:
            return Response(
                {"code": problem, "detail": MESSAGES[problem]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"username": value})


class AboutMeView(APIView):
    """Date of birth, sex and height of the signed-in person, and of nobody else."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "about_me"

    def get(self, request):
        return Response(about_data(request.user))

    def patch(self, request):
        try:
            change_about(request.user, request.data)
        except AboutError as problem:
            return Response(
                {"code": problem.code, "field": problem.field},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(about_data(request.user))


class PublicProfileView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request, display_name):
        profile = get_object_or_404(
            Profile, display_name=display_name, is_public=True, user__in=public_owners()
        )
        return Response(ProfileSerializer(profile).data)


ERASE_CHOICES = {
    "delete_everything": {
        "available": True,
        "label": "Delete everything",
        "description": (
            "Your account, profile, lab reports, results, measurements and the "
            "original lab files we kept are permanently deleted now."
        ),
    },
    "keep_for_research": {
        "available": False,
        "label": "Keep de-identified data and reports public for research",
        "description": (
            "Delete the account but leave de-identified data and reports public "
            "for research."
        ),
        "reason": "de-identification not implemented yet",
        "consent": "analytics-and-open-data",
    },
}
CLONES_NOTICE = (
    "Copies of public data that other people have already cloned are outside "
    "this instance's control and cannot be recalled."
)


class EraseAccountView(APIView):
    """Owner-only account erasure (Q57): states the notice, then deletes everything."""

    def get(self, request):
        return Response(
            {
                "notice": CLONES_NOTICE,
                "deletes": [
                    "account and profile",
                    "lab reports and results",
                    "measurements",
                    "retained original lab files",
                ],
                "choices": ERASE_CHOICES,
            }
        )

    def post(self, request):
        if settings.BIOHACKIT_DEMO_MODE and request.user.is_demo:
            return Response(
                {"detail": "The demo accounts are shared and cannot be deleted."},
                status=status.HTTP_403_FORBIDDEN,
            )
        choice = request.data.get("choice")
        if choice not in ERASE_CHOICES:
            return Response(
                {"detail": "choice must be delete_everything or keep_for_research."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if request.data.get("confirm") is not True:
            return Response(
                {"detail": "Set confirm to true to delete."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not ERASE_CHOICES[choice]["available"]:
            return Response(
                {"detail": ERASE_CHOICES[choice]["reason"]},
                status=status.HTTP_409_CONFLICT,
            )
        with transaction.atomic():
            request.user.delete()
        return Response({"notice": CLONES_NOTICE, "deleted": True})

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""allauth adapters: demo mode closes sign-up and provider linking on every path."""

from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.providers.base.constants import AuthProcess
from django.conf import settings
from django.core.exceptions import PermissionDenied


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request) -> bool:
        return not settings.BIOHACKIT_DEMO_MODE


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    """The username is left unset on social sign-up on purpose: the user is sent to
    /welcome/username, which pre-fills the provider handle (made unique) from
    GET /api/me/username so they keep or change it before it becomes public (Q1095)."""

    def is_open_for_signup(self, request, sociallogin) -> bool:
        return not settings.BIOHACKIT_DEMO_MODE

    def pre_social_login(self, request, sociallogin) -> None:
        """In demo mode no provider is linked to a shared account (Q3299): neither on
        request, nor by a sign-in that matches the account's e-mail address."""
        connects = sociallogin.state.get("process") == AuthProcess.CONNECT
        links_by_email = sociallogin.is_existing and sociallogin.account.pk is None
        if settings.BIOHACKIT_DEMO_MODE and (connects or links_by_email):
            raise PermissionDenied(
                "The demo accounts are shared and cannot be changed."
            )

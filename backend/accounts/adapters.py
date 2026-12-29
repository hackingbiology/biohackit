# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""allauth adapters: demo mode closes sign-up on every allauth path."""

from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request) -> bool:
        return not settings.BIOHACKIT_DEMO_MODE


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    """The username is left unset on social sign-up on purpose: the user is sent to
    /welcome/username, which pre-fills the provider handle (made unique) from
    GET /api/me/username so they keep or change it before it becomes public (Q1095)."""

    def is_open_for_signup(self, request, sociallogin) -> bool:
        return not settings.BIOHACKIT_DEMO_MODE

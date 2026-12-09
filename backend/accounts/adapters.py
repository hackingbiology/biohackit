# SPDX-License-Identifier: AGPL-3.0-or-later
"""allauth adapters: demo mode closes sign-up on every allauth path."""

from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request) -> bool:
        return not settings.BIOHACKIT_DEMO_MODE


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin) -> bool:
        return not settings.BIOHACKIT_DEMO_MODE

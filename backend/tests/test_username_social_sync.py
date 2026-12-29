# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Social handle sync and signal handlers (x05 b1b, Q1095)."""

import pytest
from allauth.socialaccount.models import SocialAccount, SocialLogin

from accounts.models import Profile, SocialHandle, User
from accounts.social import _on_signed_up, _on_social, sync_social_handle

PW = "correct-horse-battery-9"


def make(email: str) -> User:
    return User.objects.create_user(email=email, password=PW, username=None)


@pytest.mark.django_db
def test_discourse_connect_account_creates_rapamycin_news_handle():
    # scenario: accounts-and-profiles::social-sign-in
    user = make("d1@example.com")
    account = SocialAccount(
        user=user,
        provider="discourse_connect",
        uid="7",
        extra_data={"username": "carol", "_base_url": "https://forum.test/"},
    )
    sync_social_handle(user, account)
    handle = SocialHandle.objects.get(profile__user=user)
    assert handle.handle == "carol"
    assert handle.url == "https://forum.test/u/carol"


@pytest.mark.django_db
def test_no_handle_without_username_or_for_other_providers():
    # scenario: accounts-and-profiles::social-sign-in
    user = make("d2@example.com")
    sync_social_handle(
        user, SocialAccount(user=user, provider="discourse_connect", extra_data={})
    )
    sync_social_handle(
        user,
        SocialAccount(user=user, provider="github", extra_data={"username": "x"}),
    )
    assert not SocialHandle.objects.exists()


@pytest.mark.django_db
def test_signal_handlers_create_profile_and_handle():
    # scenario: accounts-and-profiles::social-sign-in
    plain = make("d3@example.com")
    _on_signed_up(None, plain)
    assert Profile.objects.filter(user=plain).exists()

    user = make("d4@example.com")
    account = SocialAccount(
        user=user, provider="discourse_connect", extra_data={"username": "dave"}
    )
    _on_signed_up(None, user, sociallogin=SocialLogin(user=user, account=account))
    assert SocialHandle.objects.filter(profile__user=user, handle="dave").exists()

    other = make("d5@example.com")
    account = SocialAccount(
        user=other, provider="discourse_connect", extra_data={"username": "erin"}
    )
    _on_social(None, SocialLogin(user=other, account=account))
    assert SocialHandle.objects.get(profile__user=other).url == ""

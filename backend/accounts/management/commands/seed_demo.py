# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Idempotent staging seed: one demo account and nothing else.

DEMO_USERNAME is used as the account's sign-in e-mail address; the account's
username (Q1095, the demo sign-in identifier) is "demo-user" (made unique). No measurements, ranges, doses or other health values are
created here; see docs/QUESTIONS.md (staging demo data).
"""

import os
from typing import Any

from allauth.account.models import EmailAddress
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Profile, User
from accounts.usernames import unique_username

DEMO_HANDLE = "demo-user"


class Command(BaseCommand):
    help = (
        "Create the demo account from DEMO_USERNAME and BIOHACKIT_DEMO_PASSWORD "
        "(idempotent)."
    )

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        email = os.environ.get("DEMO_USERNAME", "")
        password = settings.BIOHACKIT_DEMO_PASSWORD
        if not (email and password):
            self.stdout.write(
                "seed_demo: DEMO_USERNAME/BIOHACKIT_DEMO_PASSWORD unset, skipping"
            )
            return
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(
                email=email, password=password, is_demo=True
            )
            self.stdout.write("seed_demo: demo user created")
        else:
            if not user.is_demo:
                raise CommandError(
                    "seed_demo: DEMO_USERNAME names an existing non-demo account; "
                    "refusing to mark it as demo"
                )
            self.stdout.write("seed_demo: demo user exists")
        if not user.username:
            user.username = unique_username(DEMO_HANDLE, user=user)
            user.save(update_fields=["username", "updated_at"])
        Profile.objects.get_or_create(
            user=user, defaults={"display_name": user.username[:50]}
        )
        # Mandatory e-mail verification would otherwise block sign-in.
        EmailAddress.objects.get_or_create(
            user=user,
            email=email,
            defaults={"verified": True, "primary": True},
        )

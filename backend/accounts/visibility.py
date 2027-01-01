# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Who may read a person's data: the only place that decides it (MVP1 1.0, Q2845-Q2848).

While the trial of the first release lasts (`BIOHACKIT_TRIAL`), only that person. After it,
everybody, but only if the person then accepted that their data are public
(`public_accepted_at`, to be written by s02 t3) and their account is public (`is_public`).
The acceptance of the trial text is not public consent: never read it here (Q3679).
What a route shows of such a person (a public profile, a published protocol) stays a further
condition of that route.
"""

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, AnonymousUser
from django.db.models import QuerySet

from .models import User


def public_owners() -> QuerySet[User]:
    """The people whose data everybody may read. Nobody during the trial."""
    if settings.BIOHACKIT_TRIAL:
        return User.objects.none()
    return User.objects.filter(is_public=True, public_accepted_at__isnull=False)


def readable_owners(viewer: AbstractBaseUser | AnonymousUser) -> QuerySet[User]:
    """The people whose data `viewer` may read: the viewer, and the public ones."""
    return public_owners() | User.objects.filter(pk=viewer.pk)


def can_read(viewer: AbstractBaseUser | AnonymousUser, owner: User) -> bool:
    return readable_owners(viewer).filter(pk=owner.pk).exists()

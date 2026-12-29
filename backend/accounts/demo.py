# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Demo mode guard (x05 b1): a demo instance holds demo users only."""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db.utils import OperationalError, ProgrammingError


def check_demo_database() -> None:
    """Refuse to start in demo mode when the database holds a non-demo user."""
    if not settings.BIOHACKIT_DEMO_MODE:
        return
    from .models import User

    try:
        has_real = User.objects.filter(is_demo=False).exists()
    except (OperationalError, ProgrammingError):
        return  # tables not migrated yet: no users can exist
    if has_real:
        raise ImproperlyConfigured(
            "BIOHACKIT_DEMO_MODE is on but the database holds users that are "
            "not marked is_demo. Demo mode needs a demo-only database; "
            "use a separate data directory or turn demo mode off."
        )

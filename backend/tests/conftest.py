# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Shared fixtures: retained originals go to a temporary private store, never to the real one."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.core.files.storage import FileSystemStorage
from django.db.models.signals import pre_save
from django.utils import timezone

from accounts.models import User
from core.models import LabReport


@pytest.fixture
def public_after_trial(settings: Any) -> Iterator[None]:
    """For the tests of public answers: the trial is over, and every account that the test
    creates has accepted that its data are public. Without it nothing is public (MVP1 1.0)."""

    def accept(instance: User, **kwargs: Any) -> None:
        instance.public_accepted_at = instance.public_accepted_at or timezone.now()

    settings.BIOHACKIT_TRIAL = False
    pre_save.connect(accept, sender=User)
    yield
    pre_save.disconnect(accept, sender=User)


@pytest.fixture(autouse=True)
def fresh_cache() -> Iterator[None]:
    """Throttle counters are keyed by user id; SQLite reuses ids after a rollback."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def private_root(tmp_path: Path) -> Iterator[Path]:
    root = tmp_path / "private"
    field = LabReport._meta.get_field("original_file")
    original = field.storage
    field.storage = FileSystemStorage(location=str(root), base_url=None)
    yield root
    field.storage = original

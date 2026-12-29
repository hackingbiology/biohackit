# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Username rules (Q1095): 3-30 letters, digits, `.`, `_` or `-`; never an e-mail
address; unique ignoring case. Each refusal has a stable `code` so the web app can
show it in the reader's language; `message` is the plain-English text."""

import re

from .models import User

MIN_LENGTH = 3
MAX_LENGTH = 30
_ALLOWED = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")
FALLBACK_BASE = "member"

MESSAGES = {
    "empty": "Please enter a username.",
    "email": "A username cannot be an e-mail address.",
    "length": f"A username has {MIN_LENGTH} to {MAX_LENGTH} characters.",
    "characters": (
        "Use only letters, digits, dots, underscores and hyphens, "
        "starting with a letter or digit."
    ),
    "taken": "This username is taken. Please choose another one.",
}


def username_problem(value: str, *, user: User | None = None) -> str | None:
    """The code of the first rule `value` breaks, or None when it is acceptable."""
    if not value:
        return "empty"
    if "@" in value:
        return "email"
    if not MIN_LENGTH <= len(value) <= MAX_LENGTH:
        return "length"
    if not _ALLOWED.fullmatch(value):
        return "characters"
    taken = User.objects.filter(username__iexact=value)
    if user is not None:
        taken = taken.exclude(pk=user.pk)
    return "taken" if taken.exists() else None


def unique_username(handle: str, *, user: User | None = None) -> str:
    """A free, valid username near `handle`: cleaned, padded and suffixed with a
    number (`bob`, `bob2`, `bob3`...) when taken."""
    # A handle that looks like an e-mail address is never used, even in part.
    cleaned = "" if "@" in handle else _UNSAFE.sub("", handle)
    base = cleaned[: MAX_LENGTH - 4].strip("._-")
    if not base or not base[0].isalnum() or len(base) < MIN_LENGTH:
        base = FALLBACK_BASE
    candidate, n = base, 1
    while username_problem(candidate, user=user) is not None:
        n += 1
        candidate = f"{base}{n}"
    return candidate

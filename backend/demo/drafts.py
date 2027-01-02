# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The draft that a demo persona can try (MVP1 4.2c2a): data/demo/drafts.json, invented
and marked synthetic. It goes through `create_draft`, as a pasted block does.

A load puts the drafts of a persona back as the file gives them, like its other records:
what visitors pasted, corrected or confirmed there goes away (Q4128).
"""

import json
from collections.abc import Collection
from pathlib import Path
from typing import Any

from accounts.models import User
from drafts.models import Confirmation, Draft
from drafts.parsing import DraftError
from drafts.services import create_draft

from .load_common import LoadError, LoadSummary

DRAFTS_FILE = "drafts.json"


def read_drafts(path: Path, personas: Collection[str]) -> dict[str, Any]:
    """The block of each persona. tools/demo/check_dataset.py checked the shape."""
    top = json.loads(path.read_text(encoding="utf-8"))
    blocks = {item["persona"]: item["block"] for item in top["drafts"]}
    unknown = sorted(set(blocks) - set(personas))
    if unknown:
        raise LoadError(f"{path} names unknown personas: " + ", ".join(unknown))
    return blocks


def clear_drafts(user: User) -> None:
    Confirmation.objects.filter(owner=user).delete()
    Draft.objects.filter(owner=user).delete()


def load_draft(user: User, block: Any, summary: LoadSummary) -> None:
    if block is None:
        return
    try:
        create_draft(user, json.dumps(block))
    except DraftError as exc:
        raise LoadError(
            f"{user.username}: draft refused: {exc.code} {exc.path}"
        ) from exc
    summary.drafts += 1

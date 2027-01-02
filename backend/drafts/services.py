# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Create and correct a draft. Nothing here writes to the record of the person: only
`confirm.py` does."""

import hashlib
import json
from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from core.models import Biomarker

from .checks import UNIT_OF, VALUE_FIELD, check_line
from .models import Draft, DraftLine, LineKind, Origin, Receipt
from .parsing import (
    DraftError,
    ParsedDraft,
    ParsedLine,
    Values,
    parse,
    parse_correction,
    parse_marker,
    read_object,
)

LIFETIME = timedelta(days=7)  # ai-chat-design.md, section 5
MAX_DRAFTS = 20  # of one person, open and expired: a parameter of the code (Q3197)


class DraftConflictError(Exception):
    """The state of the draft or of its confirmation does not allow the request, or
    there is no room for a new draft; `code` says which."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def lock_person(owner_id: int) -> None:
    """One change at a time for each person, until the transaction ends."""
    get_user_model().objects.select_for_update().get(pk=owner_id)


def _digest(parsed: ParsedDraft) -> str:
    content = [
        [[line.kind, line.values, line.origin, line.parent] for line in parsed.lines],
        parsed.missing,
    ]
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()


def _add_lines(draft: Draft, lines: list[ParsedLine]) -> int:
    """Store the lines; the answer is how many warnings they have."""
    parents = {line.parent for line in lines}
    stored: list[DraftLine] = []
    for position, line in enumerate(lines):
        checked = check_line(line.kind, line.values, line.origin, position in parents)
        stored.append(
            DraftLine.objects.create(
                draft=draft,
                position=position,
                kind=line.kind,
                parent=None if line.parent is None else stored[line.parent],
                values=checked.values,
                original=line.values,
                origin=line.origin,
                substance=checked.substance,
                biomarker=checked.biomarker,
                warnings=checked.warnings,
            )
        )
    return sum(len(line.warnings) for line in stored)


def create_draft(owner: Any, block: Any) -> tuple[Draft, bool]:
    """The draft of this block, and whether it is new. The same block sent again gives
    the open draft; an expired one gives its place to a new one. Any other new draft
    needs room, and expired drafts take room too, because they are kept (Q2910)."""
    parsed = parse(block)
    digest = _digest(parsed)
    now = timezone.now()
    with transaction.atomic():
        lock_person(owner.pk)  # so that the count below holds
        drafts = Draft.objects.filter(owner=owner)
        drafts.filter(digest=digest, expires_at__lte=now).delete()
        same = drafts.filter(digest=digest).first()
        if same is not None:
            return same, False
        if drafts.count() >= MAX_DRAFTS:
            raise DraftConflictError("too_many_drafts")
        draft = Draft.objects.create(
            owner=owner,
            digest=digest,
            missing=parsed.missing,
            line_count=len(parsed.lines),
            created_at=now,
            expires_at=now + LIFETIME,
        )
        draft.warning_count = _add_lines(draft, parsed.lines)
        draft.save(update_fields=["warning_count"])
    return draft, True


def _origin_after(line: DraftLine, values: Values) -> str:
    """`told` once the person wrote the value or its unit; a value that nobody could
    read stays so until the person writes it (Q2907)."""
    field = VALUE_FIELD.get(LineKind(line.kind))
    if field is None:
        return line.origin
    fields = [field]
    if line.origin != Origin.UNREADABLE:
        fields.append(UNIT_OF[field])
    changed = any(values[name] != line.values[name] for name in fields)
    return Origin.TOLD if changed else line.origin


def take_version(draft: Draft, version: Any) -> None:
    """Move the draft to its next version, only from the one the person has read."""
    if isinstance(version, bool) or not isinstance(version, int):
        raise DraftError("not_a_version", "version")
    now = timezone.now()
    if draft.is_expired(now):
        raise DraftConflictError("expired")
    taken = Draft.objects.filter(
        pk=draft.pk, version=version, expires_at__gt=now
    ).update(version=F("version") + 1)
    if not taken:
        raise DraftConflictError("version_changed")


def _marker(kind: str, code: Any) -> Biomarker:
    """The stored indicator of this code, for a lab result."""
    marker = Biomarker.objects.filter(loinc_code=parse_marker(kind, code)).first()
    if marker is None:
        raise DraftError("unknown_marker", "loinc_code")
    return marker


def _kept_marker(line: DraftLine, values: Values) -> Biomarker | None:
    """The indicator of a line corrected before, while its name stays the same: it may
    be the choice of the person, and no column says so (Q4123)."""
    if line.corrected_at is None or values.get("name") != line.values.get("name"):
        return None
    return line.biomarker


def correct_line(draft: Draft, line: DraftLine, body: Any) -> None:
    """Change fields of a line, choose its indicator, or both; then check it again."""
    found = read_object(body, "", {"version", "values", "loinc_code"})
    chosen: Biomarker | None = None
    changes: Values = {}
    if "loinc_code" in found:
        chosen = _marker(line.kind, found["loinc_code"])
    if chosen is None or "values" in found:
        changes = parse_correction(line.kind, found.get("values"))
    with transaction.atomic():
        take_version(draft, found.get("version"))
        if Receipt.objects.filter(Q(line=line) | Q(line__parent=line)).exists():
            raise DraftConflictError("already_confirmed")
        line.refresh_from_db()
        values = {**line.values, **changes}
        line.origin = _origin_after(line, values)
        checked = check_line(
            line.kind,
            values,
            line.origin,
            line.children.exists(),
            chosen or _kept_marker(line, values),
        )
        added = len(checked.warnings) - len(line.warnings)
        line.values = checked.values
        line.substance = checked.substance
        line.biomarker = checked.biomarker
        line.warnings = checked.warnings
        line.corrected_at = timezone.now()
        line.save()
        Draft.objects.filter(pk=draft.pk).update(
            warning_count=F("warning_count") + added
        )
    draft.refresh_from_db()

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Drafts prepared by the person's own AI (MVP1 c1 part 1, design-drafts.md).

A draft is kept apart: no other app reads these tables, and nothing here writes to a
report, a product, a protocol or a profile. The rows go away with the account.
"""

from datetime import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone


class Draft(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    # Hash of the content: the same block sent twice is one draft.
    digest = models.CharField(max_length=64)
    # What the AI says is still to be completed, in its words.
    missing = models.JSONField(default=list)
    version = models.PositiveIntegerField(default=1)
    # Kept here so that the list of drafts never reads the lines.
    line_count = models.PositiveIntegerField()
    warning_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField()
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "digest"], name="draft_owner_digest_unique"
            ),
        ]

    def is_expired(self, now: datetime | None = None) -> bool:
        return self.expires_at <= (now or timezone.now())


class LineKind(models.TextChoices):
    PROFILE = "profile"
    INTAKE = "intake"
    INGREDIENT = "ingredient"
    LAB_REPORT = "lab_report"
    LAB_RESULT = "lab_result"


class Origin(models.TextChoices):
    READ = "read"
    TOLD = "told"
    UNREADABLE = "unreadable"


class DraftLine(models.Model):
    draft = models.ForeignKey(Draft, on_delete=models.CASCADE, related_name="lines")
    position = models.PositiveIntegerField()
    kind = models.CharField(max_length=10, choices=LineKind.choices)
    # The product of an ingredient, the report of a result.
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children"
    )
    # Field name -> text; the fields of each kind are in `parsing.FIELDS`.
    values = models.JSONField()
    # The values as first sent. Never changed.
    original = models.JSONField()
    # Empty where the format states no origin.
    origin = models.CharField(
        max_length=10, choices=Origin.choices, blank=True, default=""
    )
    substance = models.ForeignKey(
        "substances.Substance",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    biomarker = models.ForeignKey(
        "core.Biomarker",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    # [{"code": ..., "field": ...}]
    warnings = models.JSONField(default=list)
    corrected_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["draft", "position"], name="draft_line_position_unique"
            ),
        ]

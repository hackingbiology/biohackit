# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The jobs table (x04 d2): one row per piece of background work.

No broker and no queue library: the worker (``jobs.worker``) reads this table.
"""

from django.db import models
from django.utils import timezone

DEFAULT_MAX_ATTEMPTS = 3  # Q1521


class JobStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"


class Job(models.Model):
    """One unit of background work, run by the handler registered for ``kind``.

    ``attempts`` counts the times the job was claimed, including an attempt cut
    short by a stop of the process. ``last_error`` is the text of the last failed
    attempt and stays when a later attempt succeeds.
    """

    kind = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=10, choices=JobStatus.choices, default=JobStatus.QUEUED
    )
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=DEFAULT_MAX_ATTEMPTS)
    run_after = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "run_after"], name="jobs_status_run_after")
        ]

    def __str__(self) -> str:
        return f"{self.kind} #{self.pk} ({self.status})"

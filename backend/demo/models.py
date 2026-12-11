# SPDX-License-Identifier: AGPL-3.0-or-later
"""Demo data provenance (x05 a4b): where each loaded demo lab value came from."""

from django.db import models


class DemoProvenanceKind(models.TextChoices):
    POST = "post", "Forum post"
    SAMPLED = "sampled", "Sampled from distribution"


class DemoProvenance(models.Model):
    """Provenance of one demo `LabResult`: a pseudonymous post (pseudonym, site, post
    URL, post date, snapshot hash) or a note that the value was sampled from a
    distribution of the corpus. Nothing else about the poster is kept."""

    result = models.OneToOneField(
        "core.LabResult", on_delete=models.CASCADE, related_name="demo_provenance"
    )
    kind = models.CharField(max_length=8, choices=DemoProvenanceKind.choices)
    pseudonym = models.CharField(max_length=200, blank=True, default="")
    site = models.CharField(max_length=200, blank=True, default="")
    post_url = models.URLField(max_length=500, blank=True, default="")
    post_date = models.DateField(null=True, blank=True)
    snapshot_hash = models.CharField(max_length=64, blank=True, default="")
    note = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind="sampled", note__gt="")
                | models.Q(kind="post", post_url__gt="", snapshot_hash__gt=""),
                name="demoprovenance_post_or_sampled",
            ),
        ]

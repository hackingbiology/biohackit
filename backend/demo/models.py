# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Demo data provenance (x05 a4b): where each loaded demo lab value or therapy came from."""

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


def intervention_hash(intervention: Mapping[str, Any]) -> str:
    """SHA-256 of one protocol intervention, independent of key order."""
    text = json.dumps(intervention, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class DemoProvenanceKind(models.TextChoices):
    POST = "post", "Forum post"
    SAMPLED = "sampled", "Sampled from distribution"
    SYNTHETIC = "synthetic", "Synthetic demo data"


class DemoProvenance(models.Model):
    """Provenance of one demo `LabResult`, or of one intervention of a demo `Protocol`
    (its position in `Protocol.interventions`): a pseudonymous post (pseudonym, site,
    post URL, post date, snapshot hash), a note that the value was sampled from a
    distribution of the corpus, or a note that it is synthetic (invented, x05 b3c), which
    never names a poster or a post. Nothing else about a poster is kept.

    A protocol is editable, so an intervention row also keeps `intervention_hash`, the
    hash of the intervention it was loaded for. A row vouches only for that exact
    content: read rows through `current_provenance`, never by position alone."""

    result = models.OneToOneField(
        "core.LabResult",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="demo_provenance",
    )
    protocol = models.ForeignKey(
        "protocols.Protocol",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="demo_provenance",
    )
    intervention_index = models.PositiveIntegerField(null=True, blank=True)
    intervention_hash = models.CharField(max_length=64, blank=True, default="")
    kind = models.CharField(max_length=9, choices=DemoProvenanceKind.choices)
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
                | models.Q(kind="post", post_url__gt="", snapshot_hash__gt="")
                | models.Q(
                    kind="synthetic",
                    note__gt="",
                    pseudonym="",
                    site="",
                    post_url="",
                    post_date__isnull=True,
                    snapshot_hash="",
                ),
                name="demoprovenance_known_origin",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    result__isnull=False,
                    protocol__isnull=True,
                    intervention_index__isnull=True,
                    intervention_hash="",
                )
                | models.Q(
                    result__isnull=True,
                    protocol__isnull=False,
                    intervention_index__isnull=False,
                    intervention_hash__gt="",
                ),
                name="demoprovenance_exactly_one_target",
            ),
            models.UniqueConstraint(
                fields=["protocol", "intervention_index"],
                name="demoprovenance_one_per_intervention",
            ),
        ]

    def vouches_for(self, interventions: Sequence[Any]) -> bool:
        """True when the intervention at this row's position is still the loaded one."""
        index = self.intervention_index
        if index is None or index >= len(interventions):
            return False
        item = interventions[index]
        return (
            isinstance(item, Mapping)
            and intervention_hash(item) == self.intervention_hash
        )


def current_provenance(protocol: Any) -> dict[int, DemoProvenance]:
    """Provenance by intervention position, only where the content is unchanged."""
    rows = DemoProvenance.objects.filter(protocol=protocol)
    return {
        row.intervention_index: row
        for row in rows
        if row.intervention_index is not None
        and row.vouches_for(protocol.interventions)
    }


def synthetic_note(result: Any) -> str | None:
    """The stored note of an invented demo `LabResult`; None for any other result.
    An export carries it, because the demo banner stays on the site."""
    row = getattr(result, "demo_provenance", None)
    if row is None or row.kind != DemoProvenanceKind.SYNTHETIC:
        return None
    return str(row.note)


@receiver(post_save, sender="protocols.Protocol")
def drop_stale_provenance(
    sender: Any, instance: Any, created: bool, **kwargs: Any
) -> None:
    """An edited, moved or removed intervention loses its demo provenance: the
    row vouched for the loaded value, not for what the user typed."""
    if created:
        return
    rows = DemoProvenance.objects.filter(protocol=instance)
    stale = [row.pk for row in rows if not row.vouches_for(instance.interventions)]
    if stale:
        DemoProvenance.objects.filter(pk__in=stale).delete()

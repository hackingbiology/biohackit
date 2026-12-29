# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Evidence catalog (E01): entries with permanent addresses, imported as dated releases.

Texts and levels are stored as the source published them. Every derived row (finding,
marker row, citation) belongs to one version of one entry.
"""

from django.db import models


class CatalogSource(models.Model):
    key = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=100)
    publisher = models.CharField(max_length=200)
    licence = models.CharField(max_length=60)
    licence_url = models.URLField()
    home_url = models.URLField()


class Release(models.Model):
    source = models.ForeignKey(
        CatalogSource, on_delete=models.PROTECT, related_name="releases"
    )
    fetched_at = models.DateTimeField()
    content_hash = models.CharField(max_length=64)
    # new, changed, unchanged, withdrawn, returned; entries whose shape or kind is unknown.
    counts = models.JSONField(default=dict)
    unknown_shape = models.JSONField(default=list)
    unknown_kind = models.JSONField(default=list)

    class Meta:
        ordering = ["-id"]


class Category(models.Model):
    """A category of the source; the source groups its fine categories in sections."""

    source = models.ForeignKey(
        CatalogSource, on_delete=models.PROTECT, related_name="categories"
    )
    key = models.CharField(max_length=60)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children"
    )

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "key"], name="catalog_category_unique"
            ),
        ]


class Kind(models.TextChoices):
    SUBSTANCE = "substance"
    COMBINATION = "combination"
    PRACTICE = "practice"
    PROCEDURE = "procedure"
    AVOIDANCE = "avoidance"
    COMPARISON = "comparison"
    UNKNOWN = "unknown"


class EntryState(models.TextChoices):
    LIVE = "live"
    WITHDRAWN = "withdrawn"


class Entry(models.Model):
    """One intervention. `source` and `slug` never change: they are its address."""

    source = models.ForeignKey(
        CatalogSource, on_delete=models.PROTECT, related_name="entries"
    )
    slug = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.UNKNOWN)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="entries"
    )
    substance = models.ForeignKey(
        "substances.Substance",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="catalog_entries",
    )
    state = models.CharField(
        max_length=10, choices=EntryState.choices, default=EntryState.LIVE
    )
    current_version = models.ForeignKey(
        "EntryVersion",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )

    class Meta:
        ordering = ["slug", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "slug"], name="catalog_entry_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(substance__isnull=True)
                | models.Q(kind=Kind.SUBSTANCE),
                name="catalog_entry_only_substance_links",
            ),
        ]


class EntryVersion(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE, related_name="versions")
    release = models.ForeignKey(
        Release, on_delete=models.PROTECT, related_name="versions"
    )
    number = models.PositiveIntegerField()
    content_hash = models.CharField(max_length=64)
    title = models.CharField(max_length=300)
    url = models.URLField(max_length=300)
    doi = models.CharField(max_length=100, blank=True, default="")
    published_on = models.DateField()
    modified_on = models.DateField()
    reviewed_on = models.DateField()
    conclusion = models.TextField()
    # False: the text is kept whole in one section and nothing is derived from it.
    structure_ok = models.BooleanField()
    # {"benefit": {"high": n, ...}, "risk": {...}}: counted once, at import.
    finding_counts = models.JSONField(default=dict)

    class Meta:
        ordering = ["-number"]
        constraints = [
            models.UniqueConstraint(
                fields=["entry", "content_hash"], name="catalog_version_hash_unique"
            ),
            models.UniqueConstraint(
                fields=["entry", "number"], name="catalog_version_number_unique"
            ),
        ]


class EntryName(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE, related_name="names")
    name = models.CharField(max_length=300)
    normalised_name = models.CharField(max_length=300, db_index=True)
    is_main = models.BooleanField(default=False)
    # As the source says: the name can also mean something else.
    ambiguous = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_main", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["entry", "normalised_name"], name="catalog_name_unique"
            ),
        ]


class Section(models.Model):
    version = models.ForeignKey(
        EntryVersion, on_delete=models.CASCADE, related_name="sections"
    )
    order = models.PositiveSmallIntegerField()
    key = models.CharField(max_length=80)
    title = models.CharField(max_length=200)
    text = models.TextField()

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["version", "key"], name="catalog_section_unique"
            ),
        ]


class Side(models.TextChoices):
    BENEFIT = "benefit"
    RISK = "risk"


class Level(models.TextChoices):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    SPECULATIVE = "speculative"


class Finding(models.Model):
    """A benefit or a risk, at the level the source gave it."""

    version = models.ForeignKey(
        EntryVersion, on_delete=models.CASCADE, related_name="findings"
    )
    side = models.CharField(max_length=7, choices=Side.choices)
    level = models.CharField(max_length=11, choices=Level.choices)
    order = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=300)
    normalised_title = models.CharField(max_length=300, db_index=True)
    text = models.TextField()
    conflicted = models.BooleanField()
    # The goal the source says this finding is not central to, or empty.
    not_central_to = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        ordering = ["side", "order"]
        indexes = [models.Index(fields=["side", "level"], name="catalog_finding_level")]
        constraints = [
            models.UniqueConstraint(
                fields=["version", "side", "order"], name="catalog_finding_unique"
            ),
        ]


class MarkerRow(models.Model):
    """What the source says to measure, and why. It is not a safety rule."""

    version = models.ForeignKey(
        EntryVersion, on_delete=models.CASCADE, related_name="marker_rows"
    )
    order = models.PositiveSmallIntegerField()
    marker = models.CharField(max_length=300)
    normalised_marker = models.CharField(max_length=300, db_index=True)
    range_text = models.TextField(blank=True, default="")
    why = models.TextField(blank=True, default="")
    notes = models.TextField(blank=True, default="")
    biomarker = models.ForeignKey(
        "core.Biomarker",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["version", "order"], name="catalog_marker_unique"
            ),
        ]


class Study(models.Model):
    """A cited source, once for the whole catalog. Its label is on each citation."""

    url = models.URLField(max_length=1000, unique=True)
    pmid = models.CharField(max_length=20, blank=True, default="", db_index=True)


class Citation(models.Model):
    version = models.ForeignKey(
        EntryVersion, on_delete=models.CASCADE, related_name="citations"
    )
    study = models.ForeignKey(Study, on_delete=models.PROTECT, related_name="citations")
    order = models.PositiveSmallIntegerField()
    label = models.TextField()

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["version", "order"], name="catalog_citation_unique"
            ),
        ]

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Evidence catalog (E01): entries with permanent addresses, imported as dated releases.

Texts and levels are stored as the source published them. Every derived row (finding,
marker row, citation) belongs to one version of one entry.
"""

from django.db import models

EVIPEDIA_KEY = "evipedia"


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


class CompoundAnswer(models.Model):
    """What PubChem answered for one name; no identifier means "not found". A failed
    request is never stored. Not on EntryName, whose rows each import writes again."""

    normalised_name = models.CharField(max_length=300, unique=True)
    asked_as = models.CharField(max_length=300)
    cids = models.JSONField(default=list, blank=True)
    url = models.CharField(max_length=300)
    fetched_on = models.DateField()


class FailedLookup(models.Model):
    """A name PubChem gave no usable answer for. It says nothing about the compound: it
    only puts the name after those not asked yet, the longest-waiting first."""

    normalised_name = models.CharField(max_length=300, unique=True)
    reason = models.CharField(max_length=200)
    tried_at = models.DateTimeField()


class WikidataAnswer(models.Model):
    """What Wikidata answered for one PubChem CID; no item means that none holds it. A
    failed request is never stored. The shape of an item is `catalog.wikidata.Item`."""

    cid = models.PositiveBigIntegerField(unique=True)
    items = models.JSONField(default=list, blank=True)
    fetched_on = models.DateField()


class FailedCompoundLookup(models.Model):
    """A CID Wikidata gave no usable answer for. As FailedLookup, it is only an order."""

    cid = models.PositiveBigIntegerField(unique=True)
    reason = models.CharField(max_length=200)
    tried_at = models.DateTimeField()


class WikidataRow(models.Model):
    """A code or a synonym that the rule wrote from Wikidata, as it was written. The rule
    removes a row only while it is the same: one that staff changed is theirs."""

    code = models.OneToOneField(
        "substances.SubstanceCode",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
    )
    synonym = models.OneToOneField(
        "substances.SubstanceSynonym",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
    )
    # The system of the code, or the language of the name.
    kind = models.CharField(max_length=35)
    text = models.CharField(max_length=200)
    source = models.CharField(max_length=300)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(code__isnull=False, synonym__isnull=True)
                | models.Q(code__isnull=True, synonym__isnull=False),
                name="catalog_wikidata_code_or_synonym",
            ),
        ]


class CompoundOutcome(models.TextChoices):
    AGREED = "agreed"
    NO_COMPOUND = "no_compound"  # no name leads to a compound: a plant, a mixture
    ONLY_MAIN_NAME = "only_main_name"
    MAIN_NAME_NOT_FOUND = "main_name_not_found"
    MAIN_NAME_SEVERAL = "main_name_several"
    NAMES_DISAGREE = "names_disagree"
    STORED_CODE_DIFFERS = "stored_code_differs"


class CompoundResult(models.Model):
    """Outcome of the agreement rule for an entry, once all its names were answered."""

    entry = models.OneToOneField(
        Entry, on_delete=models.CASCADE, related_name="compound_result"
    )
    outcome = models.CharField(max_length=20, choices=CompoundOutcome.choices)
    # The code this rule stands for; null when the names did not agree.
    cid = models.PositiveBigIntegerField(null=True, blank=True)
    # The code this rule wrote and still owns, whatever the outcome is now.
    written_cid = models.PositiveBigIntegerField(null=True, blank=True)
    # [{"name": ..., "cids": [...]}], the main name first.
    found = models.JSONField(default=list)
    checked_on = models.DateField()

    class Meta:
        ordering = ["entry__name", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(outcome=CompoundOutcome.AGREED, cid__isnull=False)
                | (
                    ~models.Q(outcome=CompoundOutcome.AGREED)
                    & models.Q(cid__isnull=True)
                ),
                name="catalog_compound_cid_only_if_agreed",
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

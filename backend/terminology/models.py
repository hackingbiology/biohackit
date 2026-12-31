# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Terminology & reference data (M01 TG2). Every row carries a Source; no invented values."""

from decimal import Decimal
from typing import Any, ClassVar, Self

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Coalesce, Upper
from django.db.models.lookups import Exact

from accounts.models import Sex
from core.decimal_storage import SQLITE_SIGNIFICANT_DIGITS, stored_exactly
from substances.models import normalise_name


class Source(models.Model):
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=64, blank=True, default="")
    licence = models.CharField(max_length=200)
    url = models.URLField(max_length=500)
    retrieved_at = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "version"], name="uniq_source_name_version"
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} {self.version}".strip()


class SourcedModel(models.Model):
    """Abstract base: source is mandatory (NOT NULL) and validated on save."""

    source = models.ForeignKey(Source, on_delete=models.PROTECT)

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.source_id is None:
            raise ValidationError(f"{type(self).__name__} requires a source")
        super().save(*args, **kwargs)


def require_exact(model: models.Model, *fields: str) -> None:
    """Refuse a value the active database would store rounded (Q843)."""
    for name in fields:
        value = getattr(model, name)  # may still be the str/int the caller passed
        if value is not None and not stored_exactly(Decimal(str(value))):
            raise ValidationError(
                {
                    name: f"{name} allows at most {SQLITE_SIGNIFICANT_DIGITS} "
                    "significant digits on this database."
                }
            )


class Unit(SourcedModel):
    ucum_code = models.CharField(max_length=64, unique=True)
    display = models.CharField(max_length=100)

    def __str__(self) -> str:
        return self.ucum_code


class RowOrigin(models.TextChoices):
    PERSON = "person", "A person"
    AI = "ai", "AI"


class ReviewVerdict(models.TextChoices):
    CONFIRMED = "confirmed", "Confirmed"
    CONTESTED = "contested", "Contested"


# Field of an identity -> the value an empty one counts as; None: it is never empty.
type Identity = dict[str, int | str | None]

CONVERSION_IDENTITY: Identity = {"from_unit": None, "to_unit": None, "biomarker": 0}
STRATIFIED_IDENTITY: Identity = {
    "biomarker": None,
    "age_min_years": -1,
    "age_max_years": -1,
    "sex": "",
    "ancestry": "",
}
REFERENCE_IDENTITY: Identity = {**STRATIFIED_IDENTITY, "lab": None, "method": None}
THRESHOLD_IDENTITY: Identity = {"biomarker": None}


def _identity_value(ref: models.F, when_empty: int | str | None) -> Any:
    if when_empty is None:
        return ref
    output: models.Field[Any, Any] = (
        models.BigIntegerField()
        if isinstance(when_empty, int)
        else models.CharField(max_length=200)
    )
    return Coalesce(ref, models.Value(when_empty), output_field=output)


def one_in_use(identity: Identity) -> models.UniqueConstraint:
    """At most one active row for an identity. The empty value is written out because
    two NULLs are never equal in a SQLite index, which has no `nulls_distinct`."""
    return models.UniqueConstraint(
        *(_identity_value(models.F(name), empty) for name, empty in identity.items()),
        condition=models.Q(active_since__isnull=False),
        name="%(app_label)s_%(class)s_one_in_use",
    )


class ReviewedQuerySet[M: ReviewedModel](models.QuerySet[M]):
    """The two queries through which every read outside loader and admin goes."""

    def in_use(self) -> Self:
        return self.filter(active_since__isnull=False)

    def awaiting_resolution(self) -> models.QuerySet[M, dict[str, Any]]:
        """Only the identity of the contested rows that wait for a person: never a bound,
        a factor or the quotation. A row with a later version does not wait."""
        identity = self.model.IDENTITY
        later = self.model._default_manager.filter(
            *(
                Exact(
                    _identity_value(models.F(name), empty),
                    _identity_value(models.OuterRef(name), empty),
                )
                for name, empty in identity.items()
            ),
            pk__gt=models.OuterRef("pk"),
        )
        return self.filter(
            ~models.Exists(later),
            review_verdict=ReviewVerdict.CONTESTED,
            resolved_by="",
            active_since__isnull=True,
        ).values(*identity)


class ReviewedModel(SourcedModel):
    """Abstract: a row with the sentence of its source and its review (MVP1 design 3).

    `active_since` empty = stored, not used. A row without a verdict was stored before
    reviews existed, or still waits for one: it can never be active."""

    IDENTITY: ClassVar[Identity]

    quote = models.TextField(blank=True, default="")
    text_sha256 = models.CharField(max_length=64, blank=True, default="")
    quote_checked_on = models.DateField(null=True, blank=True)
    origin = models.CharField(
        max_length=16, choices=RowOrigin.choices, blank=True, default=""
    )
    origin_tool = models.CharField(max_length=200, blank=True, default="")
    review_tool = models.CharField(max_length=200, blank=True, default="")
    reviewed_on = models.DateField(null=True, blank=True)
    review_verdict = models.CharField(
        max_length=16, choices=ReviewVerdict.choices, blank=True, default=""
    )
    review_text = models.TextField(blank=True, default="")
    resolved_by = models.CharField(max_length=200, blank=True, default="")
    resolved_on = models.DateField(null=True, blank=True)
    active_since = models.DateField(null=True, blank=True)

    objects = ReviewedQuerySet.as_manager()

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(origin=RowOrigin.AI) & ~models.Q(origin_tool=""))
                | models.Q(origin__in=["", RowOrigin.PERSON], origin_tool=""),
                name="%(app_label)s_%(class)s_tool_only_for_ai",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    review_verdict="",
                    review_tool="",
                    review_text="",
                    reviewed_on__isnull=True,
                )
                | (
                    models.Q(
                        review_verdict__in=ReviewVerdict.values,
                        reviewed_on__isnull=False,
                        quote_checked_on__isnull=False,
                    )
                    & ~models.Q(review_tool="")
                    & ~models.Q(review_text="")
                    & ~models.Q(quote="")
                    & ~models.Q(text_sha256="")
                    & ~models.Q(origin="")
                ),
                name="%(app_label)s_%(class)s_review_is_whole",
            ),
            models.CheckConstraint(
                condition=models.Q(resolved_by="", resolved_on__isnull=True)
                | (
                    models.Q(
                        resolved_on__isnull=False,
                        review_verdict=ReviewVerdict.CONTESTED,
                    )
                    & ~models.Q(resolved_by="")
                ),
                name="%(app_label)s_%(class)s_resolved_if_contested",
            ),
            models.CheckConstraint(
                condition=models.Q(active_since__isnull=True)
                | models.Q(review_verdict=ReviewVerdict.CONFIRMED)
                | models.Q(
                    review_verdict=ReviewVerdict.CONTESTED, resolved_on__isnull=False
                ),
                name="%(app_label)s_%(class)s_active_if_reviewed",
            ),
        ]


class UnitConversion(ReviewedModel):
    """normalised = as_reported * factor. `biomarker` null = applies to any analyte."""

    IDENTITY = CONVERSION_IDENTITY

    from_unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="conversions_from"
    )
    to_unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="conversions_to"
    )
    factor = models.DecimalField(max_digits=30, decimal_places=12)
    biomarker = models.ForeignKey(
        "core.Biomarker", null=True, blank=True, on_delete=models.CASCADE
    )

    class Meta(ReviewedModel.Meta):
        constraints = [
            *ReviewedModel.Meta.constraints,
            one_in_use(CONVERSION_IDENTITY),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        require_exact(self, "factor")
        super().save(*args, **kwargs)


class RangeBase(ReviewedModel):
    """Abstract: bounds are in the analyte's own unit (never converted); at least one
    bound is set and low <= high. Concrete rows are structure only: no value is seeded."""

    biomarker = models.ForeignKey(
        "core.Biomarker", on_delete=models.CASCADE, related_name="%(class)s_set"
    )
    low = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    high = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="+")

    class Meta(ReviewedModel.Meta):
        abstract = True
        constraints = [
            *ReviewedModel.Meta.constraints,
            models.CheckConstraint(
                condition=models.Q(low__isnull=False) | models.Q(high__isnull=False),
                name="%(app_label)s_%(class)s_has_a_bound",
            ),
            models.CheckConstraint(
                condition=models.Q(low__isnull=True)
                | models.Q(high__isnull=True)
                | models.Q(low__lte=models.F("high")),
                name="%(app_label)s_%(class)s_low_lte_high",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.low is None and self.high is None:
            raise ValidationError("A range needs at least one bound")
        if self.low is not None and self.high is not None and self.low > self.high:
            raise ValidationError("Range low must not exceed high")
        if self.unit_id != self.biomarker.unit_id:
            raise ValidationError("Range unit must equal the analyte's unit")

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.source_id is None:
            raise ValidationError(f"{type(self).__name__} requires a source")
        self.clean()
        require_exact(self, "low", "high")
        super().save(*args, **kwargs)


class StratifiedRange(RangeBase):
    """Abstract: optional strata, null = all. Age band in whole years, min inclusive,
    max exclusive. Ancestry is free text (no vocabulary defined, Q50)."""

    age_min_years = models.PositiveSmallIntegerField(null=True, blank=True)
    age_max_years = models.PositiveSmallIntegerField(null=True, blank=True)
    sex = models.CharField(max_length=1, choices=Sex.choices, null=True, blank=True)
    ancestry = models.CharField(max_length=100, null=True, blank=True)

    class Meta(RangeBase.Meta):
        abstract = True
        constraints = [
            *RangeBase.Meta.constraints,
            models.CheckConstraint(
                condition=models.Q(age_min_years__isnull=True)
                | models.Q(age_max_years__isnull=True)
                | models.Q(age_min_years__lt=models.F("age_max_years")),
                name="%(app_label)s_%(class)s_age_min_lt_max",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.age_min_years is not None
            and self.age_max_years is not None
            and self.age_min_years >= self.age_max_years
        ):
            raise ValidationError("age_min_years must be below age_max_years")
        if self.sex is not None:
            self.sex = self.sex.strip() or None
        if self.sex is not None and self.sex not in Sex.values:
            raise ValidationError(f"sex must be one of {', '.join(Sex.values)}")
        if self.ancestry is not None:
            self.ancestry = self.ancestry.strip() or None


class ReferenceRange(StratifiedRange):
    IDENTITY = REFERENCE_IDENTITY

    lab = models.CharField(max_length=200, blank=True, default="")
    method = models.CharField(max_length=200, blank=True, default="")
    population = models.CharField(max_length=200, blank=True, default="")
    evidence_grade = models.CharField(max_length=100, null=True, blank=True)

    class Meta(StratifiedRange.Meta):
        constraints = [
            *StratifiedRange.Meta.constraints,
            one_in_use(REFERENCE_IDENTITY),
        ]


class OptimalRange(StratifiedRange):
    """Provenance fields are nullable so incomplete rows can exist; the selector
    `displayable_optimal_range` gates what is shown. evidence_grade is free text naming
    the grading system of the cited source (Q49)."""

    IDENTITY = STRATIFIED_IDENTITY

    population = models.CharField(max_length=200, null=True, blank=True)
    endpoint = models.CharField(max_length=200, null=True, blank=True)
    evidence_grade = models.CharField(max_length=100, null=True, blank=True)
    last_reviewed = models.DateField(null=True, blank=True)

    class Meta(StratifiedRange.Meta):
        constraints = [
            *StratifiedRange.Meta.constraints,
            one_in_use(STRATIFIED_IDENTITY),
        ]


class SafetyThreshold(RangeBase):
    IDENTITY = THRESHOLD_IDENTITY

    class Meta(RangeBase.Meta):
        constraints = [*RangeBase.Meta.constraints, one_in_use(THRESHOLD_IDENTITY)]


class BiomarkerSynonym(SourcedModel):
    """A name of a biomarker in one language, as a source writes it (E01, design 4).

    It counts as reviewed when `reviewed_at` is set, also after the account of the
    reviewer is erased. No row is seeded: staff add them in the admin (Q2745).
    """

    NAME_MAX = 300  # as long as a marker of the evidence catalog

    biomarker = models.ForeignKey(
        "core.Biomarker", on_delete=models.CASCADE, related_name="synonyms"
    )
    name = models.CharField(max_length=NAME_MAX)
    normalised_name = models.CharField(max_length=NAME_MAX, editable=False)
    language = models.CharField(
        max_length=35, help_text="Language tag, for example en, it or zh."
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["normalised_name", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["normalised_name", "language", "biomarker"],
                name="uniq_biomarker_synonym",
            ),
            models.CheckConstraint(
                condition=~models.Q(normalised_name="") & ~models.Q(language=""),
                name="biomarker_synonym_fields_set",
            ),
            models.CheckConstraint(
                condition=models.Q(reviewer__isnull=True)
                | models.Q(reviewed_at__isnull=False),
                name="biomarker_synonym_reviewer_has_a_time",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        """Said in the form: `normalised_name` is not a field of it, so Django would not
        check its length or the unique constraint there."""
        super().clean()
        normalised = normalise_name(self.name)
        if len(normalised) > self.NAME_MAX:
            raise ValidationError({"name": f"Use at most {self.NAME_MAX} characters."})
        same = type(self).objects.filter(
            normalised_name=normalised,
            language=self.language,
            biomarker_id=self.biomarker_id,
        )
        if same.exclude(pk=self.pk).exists():
            raise ValidationError({"name": "This name is already recorded."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.normalised_name = normalise_name(self.name)
        super().save(*args, **kwargs)


class LoincTerm(SourcedModel):
    """One row of the LOINC core table (Loinc.csv), user-supplied (Q10).

    OMOP CONCEPT mapping: concept_code = loinc_num, concept_name = long_common_name,
    vocabulary = source (Source.name 'LOINC', Source.version = release).
    `loinc_class` holds the CLASS column (`class` is a Python keyword).
    """

    loinc_num = models.CharField(max_length=10, unique=True)
    component = models.CharField(max_length=255, blank=True, default="")
    property = models.CharField(max_length=255, blank=True, default="")
    time_aspect = models.CharField(max_length=255, blank=True, default="")
    system = models.CharField(max_length=255, blank=True, default="")
    scale_type = models.CharField(max_length=255, blank=True, default="")
    method_type = models.CharField(max_length=255, blank=True, default="")
    loinc_class = models.CharField(max_length=255, blank=True, default="")
    long_common_name = models.CharField(max_length=255, blank=True, default="")
    short_name = models.CharField(max_length=100, blank=True, default="")
    status = models.CharField(max_length=255, blank=True, default="")
    featured = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(Upper("loinc_num"), name="loinc_num_upper_idx"),
        ]

    def __str__(self) -> str:
        return self.loinc_num

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.loinc_num = self.loinc_num.strip()
        if not self.loinc_num:
            raise ValidationError("loinc_num must not be blank")
        super().save(*args, **kwargs)


class LoincConsumerName(SourcedModel):
    """One row of ConsumerName.csv (plain-language name of a LOINC term), user-supplied.

    OMOP CONCEPT_SYNONYM mapping: concept = term, concept_synonym_name = consumer_name,
    language = English (the file carries no language column).
    """

    term = models.ForeignKey(
        LoincTerm, on_delete=models.CASCADE, related_name="consumer_names"
    )
    consumer_name = models.CharField(max_length=1000)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["term", "consumer_name"], name="uniq_loinc_consumer_name"
            )
        ]

    def __str__(self) -> str:
        return self.consumer_name


class LoincLinguisticVariant(SourcedModel):
    """One row of a per-language LinguisticVariants file (e.g. it-IT, zh-CN).

    OMOP CONCEPT_SYNONYM mapping: concept = term, concept_synonym_name = display_name
    (or long_common_name), language = `language` (BCP 47 tag).
    """

    term = models.ForeignKey(
        LoincTerm, on_delete=models.CASCADE, related_name="linguistic_variants"
    )
    language = models.CharField(max_length=10)
    component = models.CharField(max_length=255, blank=True, default="")
    system = models.CharField(max_length=255, blank=True, default="")
    short_name = models.CharField(max_length=255, blank=True, default="")
    long_common_name = models.CharField(max_length=255, blank=True, default="")
    related_names = models.TextField(blank=True, default="")
    display_name = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["term", "language"], name="uniq_loinc_variant_term_language"
            )
        ]

    def __str__(self) -> str:
        return f"{self.term_id} {self.language}"


class LoincPart(SourcedModel):
    """One row of Part.csv, user-supplied.

    OMOP CONCEPT mapping: concept_code = part_number, concept_name = part_display_name,
    vocabulary_id = LOINC, concept_class_id derived from part_type_name.
    """

    part_number = models.CharField(max_length=100, unique=True)
    part_type_name = models.CharField(max_length=255, blank=True, default="")
    part_name = models.CharField(max_length=1000, blank=True, default="")
    part_display_name = models.CharField(max_length=1000, blank=True, default="")
    status = models.CharField(max_length=100, blank=True, default="")

    def __str__(self) -> str:
        return self.part_number


class LoincPartLink(SourcedModel):
    """One row of LoincPartLink_Primary.csv: a LOINC term linked to a part.

    OMOP CONCEPT_RELATIONSHIP mapping: concept_1 = term, concept_2 = part, the
    relationship derives from the part's type (link_type_name, property kept as given).
    """

    term = models.ForeignKey(
        LoincTerm, on_delete=models.CASCADE, related_name="part_links"
    )
    part = models.ForeignKey(
        LoincPart, on_delete=models.CASCADE, related_name="term_links"
    )
    link_type_name = models.CharField(max_length=255, blank=True, default="")
    property = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["term", "part", "link_type_name", "property"],
                name="uniq_loinc_part_link",
            )
        ]

    def __str__(self) -> str:
        return f"{self.term_id} -> {self.part_id}"


class LoincAnswerList(SourcedModel):
    """One answer list (LL id) of AnswerList.csv, user-supplied.

    OMOP CONCEPT mapping: concept_code = answer_list_id (LL...), concept_name = name,
    vocabulary_id = LOINC; `oid` is the list's OID as given.
    """

    answer_list_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=1000, blank=True, default="")
    oid = models.CharField(max_length=1000, blank=True, default="")

    def __str__(self) -> str:
        return self.answer_list_id


class LoincAnswer(SourcedModel):
    """One answer (LA id, AnswerStringId) of an answer list.

    OMOP CONCEPT mapping: concept_code = answer_code (LA...), concept_name =
    display_text; CONCEPT_RELATIONSHIP list -> answer, ordered by `sequence`.
    """

    answer_list = models.ForeignKey(
        LoincAnswerList, on_delete=models.CASCADE, related_name="answers"
    )
    answer_code = models.CharField(max_length=100)
    local_answer_code = models.CharField(max_length=100, blank=True, default="")
    sequence = models.PositiveIntegerField(null=True, blank=True)
    display_text = models.CharField(max_length=1000, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["answer_list", "answer_code"], name="uniq_loinc_answer"
            )
        ]

    def __str__(self) -> str:
        return f"{self.answer_list_id} {self.answer_code}"


class LoincAnswerListLink(SourcedModel):
    """One row of LoincAnswerListLink.csv: a LOINC term uses an answer list.

    OMOP CONCEPT_RELATIONSHIP mapping: concept_1 = term, concept_2 = answer list,
    link_type (AnswerListLinkType, e.g. NORMATIVE) kept as given.
    """

    term = models.ForeignKey(
        LoincTerm, on_delete=models.CASCADE, related_name="answer_list_links"
    )
    answer_list = models.ForeignKey(
        LoincAnswerList, on_delete=models.CASCADE, related_name="term_links"
    )
    link_type = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["term", "answer_list", "link_type"],
                name="uniq_loinc_answer_list_link",
            )
        ]

    def __str__(self) -> str:
        return f"{self.term_id} -> {self.answer_list_id}"

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The rules the planner reads and the one setting it keeps for a person (M05 design 2,
MVP1 design 3). No row is seeded: a rule and a requirement enter through the loader, each
with its source, the sentence it comes from and its review."""

from typing import Any, ClassVar

from django.conf import settings
from django.db import models
from django.db.models.functions import Length
from django.db.models.lookups import Exact

from accounts.models import Sex
from terminology.models import (
    Identity,
    ReviewedModel,
    ReviewedQuerySet,
    one_in_use,
)

MAX_WINDOW_DAYS = 366
SHA256_LENGTH = 64
# `TRIM` alone removes only spaces. The last two are the no-break space and the
# full-width space of Chinese text.
BLANKS = " \t\n\v\f\r 　"

RULE_IDENTITY: Identity = {
    "substance": 0,
    "biomarker": None,
    "age_min_years": -1,
    "age_max_years": -1,
    "sex": "",
    "area": None,
}
PREPARATION_IDENTITY: Identity = {"biomarker": None, "kind": None, "substance": 0}


def _not_blank(*fields: str) -> models.Q:
    condition = models.Q()
    for name in fields:
        trimmed = models.Func(
            models.F(name),
            models.Value(BLANKS),
            function="TRIM",
            output_field=models.TextField(),
        )
        condition &= ~models.Q(Exact(trimmed, models.Value("")))
    return condition


class PlanningRow(ReviewedModel):
    """Abstract. `ReviewedModel` accepts a row that still waits for its review, because
    its first tables held rows from before reviews. Here the review is never missing, and
    a review that is there needs quotation, hash and origin (`review_is_whole`)."""

    biomarker = models.ForeignKey("core.Biomarker", on_delete=models.PROTECT)
    substance = models.ForeignKey(
        "substances.Substance", null=True, blank=True, on_delete=models.PROTECT
    )

    class Meta(ReviewedModel.Meta):
        abstract = True
        constraints = [
            *ReviewedModel.Meta.constraints,
            models.CheckConstraint(
                condition=_not_blank(
                    "review_verdict",
                    "quote",
                    "text_sha256",
                    "review_tool",
                    "review_text",
                )
                & models.Q(Exact(Length("text_sha256"), SHA256_LENGTH)),
                name="%(app_label)s_%(class)s_has_quote_and_review",
            ),
            models.CheckConstraint(
                condition=(models.Q(origin_tool="") | _not_blank("origin_tool"))
                & (models.Q(resolved_by="") | _not_blank("resolved_by")),
                name="%(app_label)s_%(class)s_names_are_not_blank",
            ),
        ]


class RuleArea(models.TextChoices):
    """The reference area a rule comes from (#8, Q3973): the three of the project, an
    international body such as WHO, or a source of no area such as a catalog entry. A
    national source of another country has no code, so it is refused (Q4172)."""

    US = "us", "United States"
    EU = "eu", "European Union"
    CN = "cn", "China"
    INTERNATIONAL = "international", "International"
    NONE = "none", "No area"


class SafetyRuleQuerySet[M: ReviewedModel](ReviewedQuerySet[M]):
    def awaiting_resolution(self) -> models.QuerySet[M, dict[str, Any]]:
        """The identity and the text of the review, which the plan shows (Q3627)."""
        waiting = super().awaiting_resolution()
        return waiting.values(*self.model.IDENTITY, "review_text")


class SafetyRule(PlanningRow):
    """Which analyte to measure with a substance, why, and how often. Without a substance
    it is a Safety Core item. Age band and sex mean what they mean in `StratifiedRange`:
    whole years, minimum included, maximum excluded, empty = everybody. Each area has its
    own rule, and none stands for another."""

    IDENTITY = RULE_IDENTITY

    reason = models.TextField()
    interval_days_start = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Days, for initiation and titration."
    )
    interval_days = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Days, for maintenance and the Safety Core."
    )
    age_min_years = models.PositiveSmallIntegerField(null=True, blank=True)
    age_max_years = models.PositiveSmallIntegerField(null=True, blank=True)
    sex = models.CharField(max_length=1, choices=Sex.choices, null=True, blank=True)
    area = models.CharField(
        max_length=16, choices=RuleArea.choices, help_text="Where its source is from."
    )
    first_active_on = models.DateField(
        null=True,
        blank=True,
        help_text="The day its identity first came into use; a new version keeps it.",
    )

    objects: ClassVar = SafetyRuleQuerySet.as_manager()

    class Meta(PlanningRow.Meta):
        constraints = [
            *PlanningRow.Meta.constraints,
            one_in_use(RULE_IDENTITY),
            models.CheckConstraint(
                condition=_not_blank("reason"), name="planning_safetyrule_has_a_reason"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(interval_days_start__isnull=True)
                    | models.Q(interval_days_start__gte=1)
                )
                & (
                    models.Q(interval_days__isnull=True)
                    | models.Q(interval_days__gte=1)
                ),
                name="planning_safetyrule_interval_from_one_day",
            ),
            models.CheckConstraint(
                condition=models.Q(interval_days_start__isnull=True)
                | models.Q(interval_days__isnull=True)
                | models.Q(interval_days_start__lte=models.F("interval_days")),
                name="planning_safetyrule_start_lte_maintenance",
            ),
            models.CheckConstraint(
                condition=models.Q(substance__isnull=False)
                | models.Q(interval_days_start__isnull=True),
                name="planning_safetyrule_core_has_no_start",
            ),
            models.CheckConstraint(
                condition=models.Q(age_min_years__isnull=True)
                | models.Q(age_max_years__isnull=True)
                | models.Q(age_min_years__lt=models.F("age_max_years")),
                name="planning_safetyrule_age_min_lt_max",
            ),
            models.CheckConstraint(
                condition=models.Q(sex__isnull=True) | models.Q(sex__in=Sex.values),
                name="planning_safetyrule_known_sex",
            ),
            models.CheckConstraint(
                condition=models.Q(active_since__isnull=True)
                | models.Q(first_active_on__isnull=False),
                name="planning_safetyrule_active_has_first_day",
            ),
            models.CheckConstraint(
                condition=models.Q(area__in=RuleArea.values),
                name="planning_safetyrule_known_area",
            ),
        ]


class PreparationKind(models.TextChoices):
    FASTING = "fasting", "Fasting"
    NOT_FASTING = "not_fasting", "Not fasting"
    TIME_WINDOW = "time_window", "Time window"
    WASHOUT = "washout", "Washout"
    INSTRUCTION = "instruction", "Instruction"


class PreparationRequirement(PlanningRow):
    """What a test asks for before the draw, as its source states it."""

    IDENTITY = PREPARATION_IDENTITY

    kind = models.CharField(max_length=16, choices=PreparationKind.choices)
    window_start = models.TimeField(null=True, blank=True)
    window_end = models.TimeField(null=True, blank=True)
    text = models.TextField()

    class Meta(PlanningRow.Meta):
        constraints = [
            *PlanningRow.Meta.constraints,
            one_in_use(PREPARATION_IDENTITY),
            models.CheckConstraint(
                condition=_not_blank("text"),
                name="planning_preparationrequirement_has_a_text",
            ),
            models.CheckConstraint(
                condition=models.Q(kind__in=PreparationKind.values),
                name="planning_preparationrequirement_known_kind",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    kind=PreparationKind.TIME_WINDOW,
                    window_start__isnull=False,
                    window_end__isnull=False,
                    window_start__lt=models.F("window_end"),
                )
                | (
                    ~models.Q(kind=PreparationKind.TIME_WINDOW)
                    & models.Q(window_start__isnull=True, window_end__isnull=True)
                ),
                name="planning_preparationrequirement_window_if_time_window",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    kind=PreparationKind.WASHOUT, substance__isnull=False
                )
                | (
                    ~models.Q(kind=PreparationKind.WASHOUT)
                    & models.Q(substance__isnull=True)
                ),
                name="planning_preparationrequirement_substance_if_washout",
            ),
        ]


class PlannerSetting(models.Model):
    """How many days apart two tests may be to share a draw. No row means zero."""

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="planner_setting",
    )
    window_days = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    window_days__gte=0, window_days__lte=MAX_WINDOW_DAYS
                ),
                name="planning_plannersetting_window_in_bounds",
            )
        ]

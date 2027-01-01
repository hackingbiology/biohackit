# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Protocol (mutable only while Draft) and its immutable versions (M03 TG-f, Q109 plain model)."""

from typing import Any, NoReturn

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ImmutableRecordError(RuntimeError):
    """Raised on any attempt to change or delete a created version or change event."""


class ImmutableQuerySet(models.QuerySet):
    def update(self, **kwargs: Any) -> NoReturn:  # type: ignore[override]
        raise ImmutableRecordError(
            "Created versions and change events cannot be updated."
        )

    def delete(self) -> NoReturn:
        raise ImmutableRecordError(
            "Created versions and change events cannot be deleted."
        )


class ImmutableModel(models.Model):
    objects = ImmutableQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self._state.adding:
            raise ImmutableRecordError(
                "A created version or change event cannot be changed."
            )
        # Always INSERT: a new instance carrying an existing pk must collide
        # (IntegrityError) instead of silently overwriting the stored row.
        kwargs.pop("force_update", None)
        kwargs["force_insert"] = True
        super().save(**kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> NoReturn:
        raise ImmutableRecordError(
            "Created versions and change events cannot be deleted."
        )


class State(models.TextChoices):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class Origin(models.TextChoices):
    CURATED = "curated"
    COMMUNITY = "community"


class Level(models.TextChoices):
    MEDICAL = "medical"
    RESEARCH = "research"


class History(models.TextChoices):
    ANALYTIC = "analytic"
    SYNTHESIZED = "synthesized"


class Protocol(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="protocols"
    )
    title = models.CharField(max_length=200)
    state = models.CharField(max_length=10, choices=State.choices, default=State.DRAFT)
    origin = models.CharField(
        max_length=10, choices=Origin.choices, default=Origin.COMMUNITY
    )
    # Chosen by the user; never inferred from content. Empty until chosen.
    level = models.CharField(
        max_length=10, choices=Level.choices, blank=True, default=""
    )
    in_effect_since = models.DateField(null=True, blank=True)
    tracked_since = models.DateField()
    history = models.CharField(
        max_length=12, choices=History.choices, default=History.ANALYTIC
    )
    lineage_note = models.TextField(blank=True, default="")
    interventions = models.JSONField(default=list)
    cycles = models.JSONField(default=list)
    measures = models.JSONField(default=list)
    goals = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    # Lineage of a fork (TG-f part 2a): the source and the exact published version copied.
    forked_from_protocol = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="forks",
    )
    forked_from_version = models.ForeignKey(
        "ProtocolVersion",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="forks",
    )

    class Meta:
        ordering = ["id"]


class ProtocolVersion(ImmutableModel):
    protocol = models.ForeignKey(
        Protocol, on_delete=models.CASCADE, related_name="versions"
    )
    number = models.PositiveIntegerField()
    snapshot = models.JSONField()
    created_at = models.DateTimeField()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    reason = models.TextField()

    class Meta:
        ordering = ["number"]
        constraints = [
            models.UniqueConstraint(
                fields=["protocol", "number"], name="protocol_version_number"
            )
        ]


class ChangeEvent(ImmutableModel):
    version = models.ForeignKey(
        ProtocolVersion, on_delete=models.CASCADE, related_name="events"
    )
    field = models.CharField(max_length=200)
    old = models.JSONField(null=True)
    new = models.JSONField(null=True)
    timestamp = models.DateTimeField()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    reason = models.TextField()

    class Meta:
        ordering = ["id"]


class Publication(models.Model):
    """Public status of a protocol: pins one version; `withheld` lists item keys such as
    `measures[1]` (position in the pinned version) kept out of public views. Mutable by
    design: every change is also recorded as a ChangeEvent."""

    protocol = models.OneToOneField(
        Protocol, on_delete=models.CASCADE, related_name="publication"
    )
    version = models.ForeignKey(
        ProtocolVersion, on_delete=models.RESTRICT, related_name="+"
    )
    withheld = models.JSONField(default=list)
    published = models.BooleanField(default=True)
    updated_at = models.DateTimeField()


class ActivationAcknowledgment(ImmutableModel):
    """Logged heightened acknowledgment given when a protocol became active (append-only)."""

    protocol = models.ForeignKey(
        Protocol, on_delete=models.CASCADE, related_name="acknowledgments"
    )
    version = models.ForeignKey(
        ProtocolVersion, on_delete=models.CASCADE, related_name="acknowledgments"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    timestamp = models.DateTimeField()
    level = models.CharField(max_length=10)
    # Item names as they were at activation, not a live reference.
    animal_derived_items = models.JSONField(default=list)
    statement = models.TextField()

    class Meta:
        ordering = ["id"]


class IntakeState(models.TextChoices):
    """The four stored adherence names (Q150). No rule or default ever sets one."""

    DONE = "done"
    PARTIAL = "partial"
    SKIPPED = "skipped"
    MISSED = "missed"


class IntakeEvent(models.Model):
    """One marked intake; only `set_intake_state` writes `state`. An older row can have a
    null state: it is not a mark, and the lists leave it out."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    protocol = models.ForeignKey(
        Protocol, on_delete=models.CASCADE, related_name="intake_events"
    )
    version = models.ForeignKey(
        ProtocolVersion, on_delete=models.CASCADE, related_name="intake_events"
    )
    # Position of the intervention in version.snapshot["interventions"], as text (Q160).
    intervention_key = models.CharField(max_length=20)
    due_date = models.DateField()
    occurrence_index = models.PositiveIntegerField()
    state = models.CharField(
        max_length=10, choices=IntakeState.choices, null=True, blank=True
    )
    state_set_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
    )
    state_set_at = models.DateTimeField(null=True, blank=True)
    entered_amount = models.DecimalField(
        max_digits=30, decimal_places=10, null=True, blank=True
    )
    # UCUM code stored as given; not converted or validated (Q158).
    entered_unit = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["due_date", "occurrence_index", "id"]
        indexes = [
            models.Index(
                fields=["owner", "due_date"], name="intake_event_owner_due_date"
            )
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["version", "intervention_key", "due_date", "occurrence_index"],
                name="intake_event_unique_occurrence",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        state__isnull=True,
                        state_set_by__isnull=True,
                        state_set_at__isnull=True,
                    )
                    | models.Q(
                        state__isnull=False,
                        state_set_by__isnull=False,
                        state_set_at__isnull=False,
                    )
                ),
                name="intake_event_state_actor_time_together",
            ),
            models.CheckConstraint(
                condition=models.Q(entered_amount__isnull=True)
                | ~models.Q(entered_unit=""),
                name="intake_event_amount_needs_unit",
            ),
        ]


class IntakeConstraintKind(models.TextChoices):
    SEPARATE_SLOTS = "separate_slots"
    MIN_DISTANCE_MINUTES = "min_distance_minutes"


class IntakeConstraint(models.Model):
    """A spacing rule between two substances, or between one substance and meals
    (`substance_b` null). Counts as sourced only when `source` is non-blank. Never seeded."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    substance_a = models.ForeignKey(
        "substances.Substance", on_delete=models.CASCADE, related_name="+"
    )
    substance_b = models.ForeignKey(
        "substances.Substance",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
    )
    kind = models.CharField(max_length=24, choices=IntakeConstraintKind.choices)
    minutes = models.PositiveIntegerField(null=True, blank=True)
    # Free-text citation; blank means the constraint is listed but not enforced.
    source = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(minutes__isnull=True) | models.Q(minutes__gt=0),
                name="intake_constraint_minutes_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    kind="separate_slots",
                    minutes__isnull=True,
                    substance_b__isnull=False,
                )
                | models.Q(kind="min_distance_minutes", minutes__isnull=False),
                name="intake_constraint_kind_fields",
            ),
        ]

    def clean(self) -> None:
        if self.minutes is not None and self.minutes <= 0:
            raise ValidationError("minutes must be positive.")
        if self.kind == IntakeConstraintKind.SEPARATE_SLOTS:
            if self.minutes is not None:
                raise ValidationError("separate_slots takes no minutes.")
            if self.substance_b_id is None:
                raise ValidationError("separate_slots needs a second substance.")
        elif self.minutes is None:
            raise ValidationError("min_distance_minutes needs minutes.")


class TherapyType(models.Model):
    """One entry of an owner's therapy catalog. A new type is a new row, never a schema
    change. Never seeded (Q148); visible to its owner only (Q201)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name"], name="therapy_type_owner_name"
            ),
            models.CheckConstraint(
                condition=~models.Q(name=""), name="therapy_type_name_not_blank"
            ),
        ]


class TherapyParameter(models.Model):
    """A parameter a therapy type exposes: a name and a unit, nothing else. There is
    deliberately no default, minimum or maximum field (Q148)."""

    therapy_type = models.ForeignKey(
        TherapyType, on_delete=models.CASCADE, related_name="parameters"
    )
    name = models.CharField(max_length=200)
    # UCUM code stored as given; not converted or validated (Q158).
    unit = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["therapy_type", "name"], name="therapy_parameter_type_name"
            ),
            models.CheckConstraint(
                condition=~models.Q(name="") & ~models.Q(unit=""),
                name="therapy_parameter_name_unit_not_blank",
            ),
        ]


class Therapy(models.Model):
    """An owner's configured therapy: a type, a typed cadence (`core.cadence` dict) and
    parameter values. Written once by `configure_therapy`; no update path (Q204)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    therapy_type = models.ForeignKey(
        TherapyType, on_delete=models.RESTRICT, related_name="therapies"
    )
    cadence = models.JSONField()
    start_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class TherapyParameterValue(models.Model):
    """A value the owner entered for one parameter, always with its unit."""

    therapy = models.ForeignKey(
        Therapy, on_delete=models.CASCADE, related_name="values"
    )
    parameter = models.ForeignKey(
        TherapyParameter, on_delete=models.RESTRICT, related_name="+"
    )
    value = models.DecimalField(max_digits=30, decimal_places=10)
    unit = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["therapy", "parameter"], name="therapy_value_one_per_parameter"
            ),
            models.CheckConstraint(
                condition=~models.Q(unit=""), name="therapy_value_needs_unit"
            ),
        ]


class TherapySessionEvent(models.Model):
    """One due session. `state` is null while pending; only `set_session_state` writes
    it. The four names are those of `IntakeState` (Q150)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    therapy = models.ForeignKey(
        Therapy, on_delete=models.CASCADE, related_name="session_events"
    )
    due_date = models.DateField()
    occurrence_index = models.PositiveIntegerField()
    state = models.CharField(
        max_length=10, choices=IntakeState.choices, null=True, blank=True
    )
    state_set_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
    )
    state_set_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due_date", "occurrence_index", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["therapy", "due_date", "occurrence_index"],
                name="therapy_session_unique_occurrence",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        state__isnull=True,
                        state_set_by__isnull=True,
                        state_set_at__isnull=True,
                    )
                    | models.Q(
                        state__isnull=False,
                        state_set_by__isnull=False,
                        state_set_at__isnull=False,
                    )
                ),
                name="therapy_session_state_actor_time_together",
            ),
        ]


class EatingPattern(models.TextChoices):
    """The closed list of `nutrition-management` "Declare the typical eating schedule/pattern"."""

    OMAD = "omad"
    CALORIE_RESTRICTION = "calorie_restriction"
    INTERMITTENT_FASTING = "intermittent_fasting"
    CONVENTIONAL = "conventional"


class NutritionPlan(models.Model):
    """The owner's declared eating pattern, window and macro split (M04 TG-h).

    Every value is what the user declared: no field has a default, and no food record is
    stored (Q141, Q142, Q145). Only `protocols.nutrition.save_plan` writes a row.
    """

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    pattern = models.CharField(max_length=30, choices=EatingPattern.choices)
    # Local wall-clock times; an end before the start is a window that crosses midnight.
    window_start = models.TimeField(null=True, blank=True)
    window_end = models.TimeField(null=True, blank=True)
    # Shares of the whole in percent, as declared by the user (Q453).
    carbohydrate_percent = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    protein_percent = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    fat_percent = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(pattern__in=EatingPattern.values),
                name="nutrition_plan_pattern_known",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(window_start__isnull=True, window_end__isnull=True)
                    | (
                        models.Q(window_start__isnull=False, window_end__isnull=False)
                        & ~models.Q(window_start=models.F("window_end"))
                    )
                ),
                name="nutrition_plan_window_both_or_neither",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        carbohydrate_percent__isnull=True,
                        protein_percent__isnull=True,
                        fat_percent__isnull=True,
                    )
                    # The explicit non-null tests matter: a comparison with NULL is
                    # unknown, and a CHECK lets an unknown result through.
                    | models.Q(
                        carbohydrate_percent__isnull=False,
                        protein_percent__isnull=False,
                        fat_percent__isnull=False,
                        carbohydrate_percent__gte=0,
                        protein_percent__gte=0,
                        fat_percent__gte=0,
                        carbohydrate_percent=100
                        - models.F("protein_percent")
                        - models.F("fat_percent"),
                    )
                ),
                name="nutrition_plan_macros_sum_to_100",
            ),
        ]


class NutritionAdherenceState(models.TextChoices):
    """The two names of `nutrition-management` "Log adherence to the nutrition plan".

    Kept apart from the four `IntakeState` names: no mapping between them is decided (Q451).
    """

    FOLLOWED = "followed"
    DEVIATED = "deviated"


class NutritionAdherence(models.Model):
    """One day of the owner's nutrition plan. A day with no row has no state.

    Only `protocols.nutrition.set_adherence` writes a row, on the owner's explicit action.
    `note` is the exception text of a deviated day.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    day = models.DateField()
    state = models.CharField(max_length=10, choices=NutritionAdherenceState.choices)
    note = models.CharField(max_length=500, blank=True)
    state_set_at = models.DateTimeField()

    class Meta:
        ordering = ["day"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "day"], name="nutrition_adherence_one_per_day"
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=NutritionAdherenceState.values),
                name="nutrition_adherence_state_known",
            ),
            models.CheckConstraint(
                condition=models.Q(note="")
                | models.Q(state=NutritionAdherenceState.DEVIATED),
                name="nutrition_adherence_note_only_when_deviated",
            ),
        ]


class ExerciseKind(models.TextChoices):
    """The planned activities of `exercise-reporting` "Define the exercise activity profile".

    HIIT is not a kind: the spec asks only whether it is performed (Q476).
    """

    STRENGTH = "strength"
    CARDIO = "cardio"
    MOBILITY = "mobility"


def _cadence_needs_activity(kind: str) -> models.CheckConstraint:
    return models.CheckConstraint(
        condition=models.Q((f"{kind}_cadence__isnull", True)) | models.Q((kind, True)),
        name=f"exercise_profile_{kind}_cadence_needs_activity",
    )


class ExerciseProfile(models.Model):
    """The owner's declared exercise activity (M04 TG-j part 1).

    Each answer is what the user declared: no field has a default. A cadence is the typed
    cadence of `core.cadence` and says when the activity is planned; nothing else about a
    session is stored. Only `protocols.exercise.save_profile` writes a row.
    """

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    strength = models.BooleanField()
    cardio = models.BooleanField()
    mobility = models.BooleanField()
    hiit = models.BooleanField()
    strength_cadence = models.JSONField(null=True, blank=True)
    cardio_cadence = models.JSONField(null=True, blank=True)
    mobility_cadence = models.JSONField(null=True, blank=True)
    # The day the cadences count from; set if and only if a cadence is given.
    start_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            *(_cadence_needs_activity(kind) for kind in ExerciseKind.values),
            models.CheckConstraint(
                condition=models.Q(
                    start_date__isnull=True,
                    strength_cadence__isnull=True,
                    cardio_cadence__isnull=True,
                    mobility_cadence__isnull=True,
                )
                | (
                    models.Q(start_date__isnull=False)
                    & (
                        models.Q(strength_cadence__isnull=False)
                        | models.Q(cardio_cadence__isnull=False)
                        | models.Q(mobility_cadence__isnull=False)
                    )
                ),
                name="exercise_profile_start_date_with_a_cadence",
            ),
        ]


class ExerciseSessionEvent(models.Model):
    """One planned session the owner marked. A due session with no row has no state.

    Only `protocols.exercise.set_session_state` writes a row, on the owner's explicit
    action. The four names are those of `IntakeState` (Q150).
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    kind = models.CharField(max_length=10, choices=ExerciseKind.choices)
    due_date = models.DateField()
    occurrence_index = models.PositiveIntegerField()
    state = models.CharField(max_length=10, choices=IntakeState.choices)
    note = models.CharField(max_length=500, blank=True)
    state_set_at = models.DateTimeField()

    class Meta:
        ordering = ["due_date", "kind", "occurrence_index"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "kind", "due_date", "occurrence_index"],
                name="exercise_session_unique_occurrence",
            ),
            models.CheckConstraint(
                condition=models.Q(kind__in=ExerciseKind.values),
                name="exercise_session_kind_known",
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=IntakeState.values),
                name="exercise_session_state_known",
            ),
            models.CheckConstraint(
                condition=models.Q(occurrence_index__gte=1),
                name="exercise_session_occurrence_from_one",
            ),
        ]

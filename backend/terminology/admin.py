# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from typing import Any

from django import forms
from django.apps import apps
from django.contrib import admin
from django.http import HttpRequest
from django.utils import timezone

from core.models import Biomarker

from .models import (
    BiomarkerSynonym,
    OptimalRange,
    ReferenceRange,
    ReviewedModel,
    SafetyThreshold,
    Source,
    UnitConversion,
)

REVIEWED_MODELS = (UnitConversion, ReferenceRange, OptimalRange, SafetyThreshold)


@admin.register(*REVIEWED_MODELS)
class ReviewedRowAdmin(admin.ModelAdmin):  # type: ignore[type-arg]  # not generic at run time
    """Shows a row with its quotation and review. A row changes only through its seed
    file and a new review (MVP1 design 3), so nobody adds, edits or deletes one here."""

    list_display = [
        "__str__",
        "source",
        "review_verdict",
        "resolved_by",
        "active_since",
    ]
    list_select_related = ["source"]

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False


def _cited_by_a_reviewed_table(source: Source) -> bool:
    """The reviewed tables of every app count; apps above this one are not imported."""
    return any(
        model._default_manager.filter(source=source).exists()
        for model in apps.get_models()
        if issubclass(model, ReviewedModel)
    )


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):  # type: ignore[type-arg]  # not generic at run time
    """A new name can have a new source. One that a reviewed table cites is evidence of
    that row, also when the row is not in use: it is not edited or deleted."""

    def has_change_permission(
        self, request: HttpRequest, obj: Source | None = None
    ) -> bool:
        if obj is not None and _cited_by_a_reviewed_table(obj):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(
        self, request: HttpRequest, obj: Source | None = None
    ) -> bool:
        if obj is not None and _cited_by_a_reviewed_table(obj):
            return False
        return super().has_delete_permission(request, obj)


class BiomarkerChoice(forms.ModelChoiceField):  # type: ignore[type-arg]  # not generic at run time
    """Two biomarkers can have the same name: the code tells them apart."""

    def label_from_instance(self, obj: Biomarker) -> str:
        return f"{obj.name} ({obj.loinc_code})"


@admin.register(BiomarkerSynonym)
class BiomarkerSynonymAdmin(admin.ModelAdmin):  # type: ignore[type-arg]  # not generic at run time
    """Saving a name here is its review (E01, design 4)."""

    list_display = ["name", "language", "biomarker", "source", "reviewed_at"]
    list_select_related = ["biomarker", "source"]
    search_fields = ["name", "biomarker__name", "biomarker__loinc_code"]
    readonly_fields = ["reviewer", "reviewed_at"]

    def formfield_for_foreignkey(
        self, db_field: Any, request: HttpRequest, **kwargs: Any
    ) -> Any:
        if db_field.name == "biomarker":
            kwargs["form_class"] = BiomarkerChoice
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(
        self, request: HttpRequest, obj: BiomarkerSynonym, form: Any, change: bool
    ) -> None:
        assert request.user.is_authenticated  # the admin site lets nobody else in
        obj.reviewer = request.user
        obj.reviewed_at = timezone.now()
        super().save_model(request, obj, form, change)

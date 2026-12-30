# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from typing import Any

from django import forms
from django.contrib import admin
from django.http import HttpRequest
from django.utils import timezone

from core.models import Biomarker

from .models import (
    BiomarkerSynonym,
    OptimalRange,
    ReferenceRange,
    SafetyThreshold,
    Source,
)

# Source: every other row here needs one, and a new name can have a new source.
admin.site.register([ReferenceRange, OptimalRange, SafetyThreshold, Source])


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

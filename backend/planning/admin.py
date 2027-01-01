# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.contrib import admin

from terminology.admin import ReviewedRowAdmin

from .models import PreparationRequirement, SafetyRule


@admin.register(SafetyRule, PreparationRequirement)
class PlanningRowAdmin(ReviewedRowAdmin):
    """Shows for which analyte and substance a row is; it changes nothing."""

    list_display = [*ReviewedRowAdmin.list_display, "biomarker", "substance"]
    list_select_related = ["source", "biomarker", "substance"]

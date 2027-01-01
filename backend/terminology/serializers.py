# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Range serializers. Decimals are strings (DRF default), never floats. `status` is
computed only by `services.range_status` and only when the context carries a value. A
safety threshold with one bound never says "within": it names the side not checked."""

from decimal import Decimal
from typing import Any

from rest_framework import serializers  # type: ignore[import-untyped]  # DRF ships no stubs

from core.models import Biomarker

from .models import (
    LoincTerm,
    OptimalRange,
    RangeBase,
    ReferenceRange,
    SafetyThreshold,
    Source,
)
from .services import THRESHOLD_ONE_SIDE_ONLY, range_status, unchecked_side


class SourceSerializer(serializers.ModelSerializer[Source]):  # type: ignore[misc]  # base is Any: DRF untyped
    class Meta:
        model = Source
        fields = ["name", "version", "licence", "url", "retrieved_at"]


class LoincTermSerializer(serializers.ModelSerializer[LoincTerm]):  # type: ignore[misc]  # base is Any: DRF untyped
    source = SourceSerializer()

    class Meta:
        model = LoincTerm
        fields = [
            "loinc_num",
            "long_common_name",
            "short_name",
            "component",
            "system",
            "property",
            "scale_type",
            "status",
            "source",
        ]


class BiomarkerSerializer(serializers.ModelSerializer[Biomarker]):  # type: ignore[misc]  # base is Any: DRF untyped
    unit = serializers.CharField(source="unit.ucum_code")

    class Meta:
        model = Biomarker
        fields = ["loinc_code", "name", "unit"]


class _RangeSerializer(serializers.ModelSerializer[Any]):  # type: ignore[misc]  # base is Any: DRF untyped
    unit = serializers.CharField(source="unit.ucum_code")
    source = SourceSerializer()
    status = serializers.SerializerMethodField()

    def get_status(self, obj: RangeBase) -> str | None:
        value: Decimal | None = self.context.get("value")
        if value is None:
            return None
        return range_status(value, obj.low, obj.high)


class ReferenceRangeSerializer(_RangeSerializer):
    class Meta:
        model = ReferenceRange
        fields = [
            "low",
            "high",
            "unit",
            "source",
            "status",
            "lab",
            "method",
            "population",
        ]


class OptimalRangeSerializer(_RangeSerializer):
    class Meta:
        model = OptimalRange
        fields = [
            "low",
            "high",
            "unit",
            "source",
            "status",
            "population",
            "endpoint",
            "evidence_grade",
            "last_reviewed",
        ]


class SafetyThresholdSerializer(_RangeSerializer):
    unchecked_side = serializers.SerializerMethodField()

    class Meta:
        model = SafetyThreshold
        fields = ["low", "high", "unit", "source", "status", "unchecked_side"]

    def get_unchecked_side(self, obj: RangeBase) -> str | None:
        return unchecked_side(obj.low, obj.high)

    def get_status(self, obj: RangeBase) -> str | None:
        status = super().get_status(obj)
        if status == "within" and self.get_unchecked_side(obj) is not None:
            return THRESHOLD_ONE_SIDE_ONLY
        return status

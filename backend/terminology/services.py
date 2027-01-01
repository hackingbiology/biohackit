# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING, Final, Literal

from django.core.exceptions import ValidationError

from .models import Unit, UnitConversion

if TYPE_CHECKING:
    from core.models import Biomarker

THRESHOLD_ONE_SIDE_ONLY: Final = "threshold_one_side_only"


@dataclass(frozen=True)
class Normalized:
    reported_value: Decimal
    reported_unit: str
    value: Decimal
    unit: str
    source_id: int | None


def _unit(code: str) -> Unit:
    try:
        return Unit.objects.get(ucum_code=code)
    except Unit.DoesNotExist:
        raise ValidationError(f"Unknown UCUM unit: {code!r}") from None


def normalize_value(
    value: object,
    unit: str,
    target_unit: str,
    biomarker: "Biomarker | None" = None,
) -> Normalized:
    """Deterministic: only stored factors in use. Prefers an analyte-specific conversion."""
    amount = Decimal(str(value))
    src, dst = _unit(unit), _unit(target_unit)
    if src == dst:
        return Normalized(amount, unit, amount, target_unit, None)
    qs = UnitConversion.objects.in_use().filter(from_unit=src, to_unit=dst)
    conv = None
    if biomarker is not None:
        conv = qs.filter(biomarker=biomarker).first()
    conv = conv or qs.filter(biomarker__isnull=True).first()
    if conv is None:
        raise ValidationError(f"No conversion {unit} -> {target_unit}")
    return Normalized(amount, unit, amount * conv.factor, target_unit, conv.source_id)


def range_status(
    value: Decimal, low: Decimal | None, high: Decimal | None
) -> Literal["below", "within", "above"]:
    """Bounds are inclusive; a None bound is open."""
    if low is not None and value < low:
        return "below"
    if high is not None and value > high:
        return "above"
    return "within"


def unchecked_side(
    low: Decimal | None, high: Decimal | None
) -> Literal["low", "high"] | None:
    """The side on which a safety threshold has no bound, so nothing is checked there."""
    if low is None:
        return "low"
    return "high" if high is None else None

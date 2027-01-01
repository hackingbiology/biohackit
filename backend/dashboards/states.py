# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Status and reason codes of M09 (design section 4). No code here is a sentence."""

from core.phenoage import (
    REASON_CRP_NOT_POSITIVE,
    REASON_MISSING,
    REASON_MORTALITY_OUT_OF_RANGE,
    REASON_NOT_FINITE,
)
from core.phenoage_binding import (
    REASON_AMBIGUOUS,
    REASON_NOT_MAPPED,
    REASON_UNIT_NOT_CONVERTIBLE,
)
from core.result_ranges import (
    AMBIGUOUS_THRESHOLDS,
    NO_RANGE_FOR_PERSON,
    NO_REFERENCE_RANGE,
    NO_SAFETY_THRESHOLD,
    RANGE_CONTESTED,
    THRESHOLD_CONTESTED,
)

DATA_REASONS: frozenset[str] = frozenset(
    {
        "no_results",
        "no_dated_result",
        "no_value_in_analyte_unit",
        "all_results_excluded",
    }
)
RANGE_REASONS: frozenset[str] = frozenset(
    {
        "no_range",
        NO_REFERENCE_RANGE,
        NO_RANGE_FOR_PERSON,
        RANGE_CONTESTED,
        NO_SAFETY_THRESHOLD,
        THRESHOLD_CONTESTED,
        AMBIGUOUS_THRESHOLDS,
        "no_birth_date",
        "no_sex",
    }
)
GROUP_REASONS: frozenset[str] = frozenset({"no_groups_defined"})
CLOCK_REASONS: frozenset[str] = frozenset(
    {
        "no_clock_reading",
        "inputs_undated",
        "no_uncertainty_source",
        REASON_NOT_MAPPED,
        REASON_MISSING,
        REASON_NOT_FINITE,
        REASON_AMBIGUOUS,
        REASON_UNIT_NOT_CONVERTIBLE,
        REASON_CRP_NOT_POSITIVE,
        REASON_MORTALITY_OUT_OF_RANGE,
    }
)
TREND_REASONS: frozenset[str] = frozenset(
    {"no_rule", "insufficient_points", "insufficient_span"}
)
PORT_REASONS: frozenset[str] = frozenset({"module_not_available"})

REASON_CODES: frozenset[str] = (
    DATA_REASONS
    | RANGE_REASONS
    | GROUP_REASONS
    | CLOCK_REASONS
    | TREND_REASONS
    | PORT_REASONS
)
SIGNAL_CODES: frozenset[str] = frozenset(
    {"critical_value", "sustained_trend", "sudden_jump"}
)

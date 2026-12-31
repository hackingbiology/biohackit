# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""One way to build a row of a reviewed table in a test. Every value is invented."""

from datetime import date
from typing import Any

from django.db import connection

from terminology.models import ReviewedModel

REVIEW: dict[str, Any] = {
    "quote": "INVENTED QUOTATION, test only",
    "text_sha256": "0" * 64,
    "quote_checked_on": date(2026, 1, 1),
    "origin": "ai",
    "origin_tool": "TEST TOOL A",
    "review_tool": "TEST TOOL B",
    "reviewed_on": date(2026, 1, 2),
    "review_verdict": "confirmed",
    "review_text": "INVENTED REVIEW, test only",
}
CONTESTED: dict[str, Any] = {
    **REVIEW,
    "review_verdict": "contested",
    "review_text": "INVENTED DOUBT, test only",
}
RESOLVED: dict[str, Any] = {
    **CONTESTED,
    "resolved_by": "Test Person",
    "resolved_on": date(2026, 1, 3),
}


def in_use[M: ReviewedModel](model: type[M], **fields: Any) -> M:
    """A confirmed row that is in use."""
    return model.objects.create(
        **{**REVIEW, "active_since": date(2026, 1, 4), **fields}
    )


def allow_two_in_use(model: type[ReviewedModel]) -> None:
    """Drop the constraint until the test rolls back, to test a second line of defence."""
    name = f"terminology_{model._meta.model_name}_one_in_use"
    with connection.cursor() as cursor:
        cursor.execute(f"DROP INDEX {connection.ops.quote_name(name)}")


def reviewed_conversion_fields(**fields: Any) -> dict[str, Any]:
    """The review part of a `unit_conversion` row of a seed file."""
    return {
        **REVIEW,
        "quote_checked_on": "2026-01-01",
        "reviewed_on": "2026-01-02",
        "resolved_by": None,
        "resolved_on": None,
        "resolution": None,
        **fields,
    }

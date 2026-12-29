# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What the active database can hold of a decimal without rounding it (Q843).

PostgreSQL NUMERIC keeps every digit. SQLite has no exact decimal type: Django stores a
DecimalField as REAL, good for 15 significant digits. A value with more digits would be
stored rounded, so the write path refuses it instead (provenance: never rounded).
"""

from decimal import Decimal

from django.db import connection

SQLITE_SIGNIFICANT_DIGITS = 15


def significant_digits(value: Decimal) -> int:
    """Digits of `value` without leading or trailing zeros (0 counts as one)."""
    digits = "".join(map(str, value.as_tuple().digits)).strip("0")
    return len(digits) or 1


def stored_exactly(value: Decimal) -> bool:
    """True when the active database keeps `value` digit for digit."""
    if connection.vendor != "sqlite":
        return True
    return significant_digits(value) <= SQLITE_SIGNIFICANT_DIGITS

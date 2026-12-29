# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write a wide decimal the way the active engine allows (Q843).

PostgreSQL NUMERIC keeps every digit. SQLite stores a DecimalField as REAL (15
significant digits), so the write path refuses wider values instead of rounding them.
`write_wide` runs the write when the engine can keep the value exactly, and checks the
refusal otherwise.
"""

from collections.abc import Callable
from decimal import Decimal

import pytest

from core.decimal_storage import stored_exactly


def write_wide[T](write: Callable[[], T], written: str, message: str) -> T | None:
    """The result of `write()`, or None after checking it raised ValueError(message)."""
    if stored_exactly(Decimal(written)):
        return write()
    with pytest.raises(ValueError, match=message):
        write()
    return None

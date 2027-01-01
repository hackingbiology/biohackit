# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The tests a synthetic persona declares in its protocol (M05 b10 part 2)."""

from collections.abc import Mapping
from typing import Any


def declared_tests(plan: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The `measures` of the file as the protocol service takes them. The protocol has no
    place for their provenance: the mark of the file and the demo banner cover it (Q3823)."""
    return [
        {key: value for key, value in item.items() if key != "provenance"}
        for item in plan.get("measures", [])
    ]

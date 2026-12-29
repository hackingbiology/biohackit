# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""LOINC search entry point; the database-specific code lives in `search_backends`."""

from .search_backends import search_loinc

__all__ = ["search_loinc"]

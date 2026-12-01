# SPDX-License-Identifier: AGPL-3.0-or-later
"""LOINC search entry point; the database-specific code lives in `search_backends`."""

from .search_backends import search_loinc

__all__ = ["search_loinc"]

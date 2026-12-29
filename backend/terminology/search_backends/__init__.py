# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""LOINC search through one adapter, chosen by the connection's database vendor.

Every backend honours the same contract: terms matching the query, each once, ordered
exact code first, relevance descending, loinc_num ascending.
"""

from django.db import connection
from django.db.models import QuerySet

from terminology.models import LoincTerm


def search_loinc(q: str) -> QuerySet[LoincTerm]:
    """Terms matching `q`, ordered: exact code first, relevance desc, loinc_num asc."""
    if connection.vendor == "sqlite":
        from . import sqlite

        return sqlite.search_loinc(q)
    from . import postgres

    return postgres.search_loinc(q)


def rebuild_index() -> None:
    """Re-index all LOINC names (SQLite FTS5 'rebuild'); a no-op on other databases."""
    if connection.vendor == "sqlite":
        from . import sqlite

        sqlite.rebuild(connection)

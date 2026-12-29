# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from typing import Any

from django.apps import AppConfig
from django.db import connections
from django.db.backends.signals import connection_created
from django.db.models.signals import post_migrate


def ensure_search_index(using: str, **kwargs: Any) -> None:
    """After migrations, restore the SQLite FTS5 triggers a table rebuild may have dropped."""
    connection = connections[using]
    if connection.vendor == "sqlite":
        from terminology.search_backends import sqlite

        sqlite.ensure_index(connection)


class TerminologyConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "terminology"

    def ready(self) -> None:
        from terminology.search_backends import sqlite

        connection_created.connect(sqlite.register_functions)
        post_migrate.connect(ensure_search_index, sender=self)

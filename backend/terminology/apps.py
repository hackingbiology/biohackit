# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Any

from django.apps import AppConfig
from django.db import connections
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
        post_migrate.connect(ensure_search_index, sender=self)

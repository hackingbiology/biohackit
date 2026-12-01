# SPDX-License-Identifier: AGPL-3.0-or-later
"""SQLite only: FTS5 search tables and sync triggers (SQL lives in the search adapter)."""

from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps

from terminology.search_backends import sqlite


def create_index(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    if schema_editor.connection.vendor == "sqlite":
        sqlite.create_index(schema_editor.connection)


def drop_index(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    if schema_editor.connection.vendor == "sqlite":
        sqlite.drop_index(schema_editor.connection)


class Migration(migrations.Migration):
    dependencies = [
        ("terminology", "0009_loinc_answer_lists"),
    ]

    operations = [migrations.RunPython(create_index, drop_index)]

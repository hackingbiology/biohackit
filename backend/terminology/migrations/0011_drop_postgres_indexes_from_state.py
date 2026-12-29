# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The models no longer declare the PostgreSQL GIN indexes; the search adapter owns them.

State only: databases that already have the indexes keep them. On PostgreSQL the adapter
also creates any that are missing (IF NOT EXISTS).
"""

from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps

from terminology.search_backends import postgres

_REMOVED = {
    "loincterm": [
        "loinc_trgm_long_idx",
        "loinc_trgm_short_idx",
        "loinc_trgm_comp_idx",
        "loinc_fts_idx",
    ],
    "loincconsumername": ["loinc_trgm_cn_idx"],
    "loinclinguisticvariant": [
        "loinc_trgm_lv_long_idx",
        "loinc_trgm_lv_short_idx",
        "loinc_trgm_lv_comp_idx",
        "loinc_trgm_lv_disp_idx",
    ],
}


def install(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        postgres.install_indexes(schema_editor.connection)


class Migration(migrations.Migration):
    dependencies = [
        ("terminology", "0010_loinc_sqlite_search"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RemoveIndex(model_name=model, name=name)
                for model, names in _REMOVED.items()
                for name in names
            ],
            database_operations=[
                migrations.RunPython(install, migrations.RunPython.noop)
            ],
        )
    ]

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The reference area of a monitoring rule. The area of a stored rule is not known and is
never guessed, so a database that holds rules stops here, before any change. No release
ever held one. The way back would lose the area, so it stops too."""

from typing import Any

import django.db.models.functions.comparison
from django.db import migrations, models


def refuse_stored_rules(apps: Any, schema_editor: Any) -> None:
    stored = apps.get_model("planning", "SafetyRule").objects.count()
    if stored:
        raise RuntimeError(
            f"planning_safetyrule holds {stored} monitoring rule(s). This migration "
            "changes what identifies a rule (its reference area) and guesses no area. "
            "Nothing was changed. Remove these rules, migrate, then load them again "
            "with seed_reference from a file that fits the new version."
        )


class Migration(migrations.Migration):
    dependencies = [("planning", "0001_initial")]

    operations = [
        migrations.RunPython(refuse_stored_rules, migrations.RunPython.noop),
        migrations.RemoveConstraint(
            model_name="safetyrule", name="planning_safetyrule_one_in_use"
        ),
        # The default is never used: the table is empty here.
        migrations.AddField(
            model_name="safetyrule",
            name="area",
            field=models.CharField(
                choices=[
                    ("us", "United States"),
                    ("eu", "European Union"),
                    ("cn", "China"),
                    ("international", "International"),
                    ("none", "No area"),
                ],
                default="",
                help_text="Where its source is from.",
                max_length=16,
            ),
            preserve_default=False,
        ),
        migrations.AddConstraint(
            model_name="safetyrule",
            constraint=models.UniqueConstraint(
                django.db.models.functions.comparison.Coalesce(
                    models.F("substance"),
                    models.Value(0),
                    output_field=models.BigIntegerField(),
                ),
                models.F("biomarker"),
                django.db.models.functions.comparison.Coalesce(
                    models.F("age_min_years"),
                    models.Value(-1),
                    output_field=models.BigIntegerField(),
                ),
                django.db.models.functions.comparison.Coalesce(
                    models.F("age_max_years"),
                    models.Value(-1),
                    output_field=models.BigIntegerField(),
                ),
                django.db.models.functions.comparison.Coalesce(
                    models.F("sex"),
                    models.Value(""),
                    output_field=models.CharField(max_length=200),
                ),
                models.F("area"),
                condition=models.Q(("active_since__isnull", False)),
                name="planning_safetyrule_one_in_use",
            ),
        ),
        migrations.AddConstraint(
            model_name="safetyrule",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("area__in", ["us", "eu", "cn", "international", "none"])
                ),
                name="planning_safetyrule_known_area",
            ),
        ),
        # Undone first on the way back.
        migrations.RunPython(migrations.RunPython.noop, refuse_stored_rules),
    ]

# SPDX-License-Identifier: AGPL-3.0-or-later
from django.db import migrations, models


def backfill_usernames(apps, schema_editor):
    """Give every existing user `member-<id>`: unique, and never derived from the
    e-mail address, so the migration cannot expose it. Users may change it later."""
    User = apps.get_model("accounts", "User")
    for user in User.objects.filter(username__isnull=True).iterator():
        User.objects.filter(pk=user.pk).update(username=f"member-{user.pk}")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_user_is_demo"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="username",
            field=models.CharField(blank=True, max_length=30, null=True),
        ),
        migrations.RunPython(backfill_usernames, migrations.RunPython.noop),
    ]

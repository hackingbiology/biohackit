# SPDX-License-Identifier: AGPL-3.0-or-later
"""Formerly turned core_measurement into a TimescaleDB hypertable (M00 Q4).

x04 dropped TimescaleDB: this step now does nothing, so databases that already applied
it are unchanged and new databases keep the plain table. The name is kept so the
migration graph stays valid. Listing by time uses the (user, time) index of 0015.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]

    operations: list[migrations.operations.base.Operation] = []

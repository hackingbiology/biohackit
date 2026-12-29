# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
from django.contrib import admin

from .models import OptimalRange, ReferenceRange, SafetyThreshold

admin.site.register([ReferenceRange, OptimalRange, SafetyThreshold])

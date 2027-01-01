# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""A demo persona marks an intake and changes its dose on the same day (M05 a5). The dose
of the change is invented by the test; the stored demo holds no such day yet (task g1)."""

from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from protocols.models import IntakeEvent

DATASET = Path(django_settings.BASE_DIR).parent / "data" / "demo" / "personas.json"
INTAKES = "/api/daily-log/intakes/"


# scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
@pytest.mark.django_db
def test_a_persona_finds_a_marked_intake_once_after_changing_its_dose(
    settings: Any,
) -> None:
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass"
    call_command("load_demo", personas=str(DATASET), verbosity=0)
    persona = APIClient().get("/api/demo/personas").json()[0]
    visitor = APIClient()
    login = {"username": persona["username"], "password": persona["password"]}
    assert visitor.post("/api/demo/login", login, format="json").status_code == 200
    day = timezone.now().date().isoformat()

    def rows() -> list[dict[str, Any]]:
        groups = visitor.get(INTAKES, {"date": day}).json()["groups"]
        return [row for group in groups for row in group["intakes"]]

    before = rows()
    chosen = before[0]
    marked = visitor.put(chosen["mark_url"], {"state": "done"}, format="json")
    assert marked.status_code == 200, marked.content

    plan = f"/api/protocols/{chosen['protocol']}/"
    # Like the form, the change sends only the fields that have a value.
    interventions = [
        {field: value for field, value in item.items() if value not in (None, "")}
        for item in visitor.get(plan).json()["interventions"]
    ]
    key = int(chosen["intervention_key"])
    assert interventions[key]["amount"] == chosen["dose"]["amount"] != "7"
    interventions[key]["amount"] = "7"
    body = {"interventions": interventions, "reason": "test", "acknowledge": True}
    changed = visitor.patch(plan, body, format="json")
    assert changed.status_code == 200, changed.content

    after = rows()
    same = [
        row
        for row in after
        if (row["intervention"], row["occurrence_index"])
        == (chosen["intervention"], chosen["occurrence_index"])
    ]
    assert [(r["mark_url"], r["state"], r["dose"]) for r in same] == [
        (chosen["mark_url"], "done", chosen["dose"])
    ]
    assert same[0]["marked_before_change"] is False
    assert len(after) == len(before)
    new = f"{INTAKES}{chosen['protocol']}/2/{key}/{day}/{chosen['occurrence_index']}/"
    stored = IntakeEvent.objects.count()
    refused = visitor.put(new, {"state": "done"}, format="json")
    assert refused.status_code == 409, refused.content
    assert refused.json()["mark_url"] == chosen["mark_url"]
    assert IntakeEvent.objects.count() == stored

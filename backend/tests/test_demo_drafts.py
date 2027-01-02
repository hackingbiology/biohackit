# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The draft that a demo persona can try (MVP1 4.2c2a): the committed data/demo/drafts.json,
loaded by load_demo and used through the API. Every answer is checked against the contract."""

import json
import shutil
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from rest_framework.test import APIClient

from accounts.models import User
from core.models import LabReport
from drafts.models import Confirmation, Draft
from terminology.models import BiomarkerSynonym
from tests.test_drafts import URL, codes, correct, expire, matches, read, send
from tests.test_drafts_confirm import confirm, lab_report, stored, undo
from tests.test_drafts_markers import choose

DEMO = Path(django_settings.BASE_DIR).parent / "data" / "demo"
PASSWORD = "demo-pass-phrase-9"
PERSONA = "self-tracker"
HBA1C, GLUCOSE, CRP = "4548-4", "1558-6", "30522-7"
# The lines of the draft: a report with two results, then a report with one.
BY_HAND, NO_UNIT, ALREADY = 1, 2, 4

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def password(settings) -> None:
    settings.BIOHACKIT_DEMO_PASSWORD = PASSWORD


def load(folder: Path = DEMO) -> str:
    out = StringIO()
    call_command("load_demo", personas=str(folder / "personas.json"), stdout=out)
    return out.getvalue()


def signed_in() -> APIClient:
    api = APIClient()
    assert api.login(email=f"{PERSONA}@demo.invalid", password=PASSWORD)
    return api


def the_draft(api: APIClient) -> Any:
    [summary] = matches("GET", URL, api.get(URL), 200)
    assert summary["state"] == "open"
    return read(api, summary["id"])


def edited(tmp_path: Path, **changes: Any) -> Path:
    """A copy of the demo files with other keys in drafts.json."""
    shutil.copy(DEMO / "personas.json", tmp_path)
    data = json.loads((DEMO / "drafts.json").read_text(encoding="utf-8"))
    text = json.dumps({**data, **changes})
    (tmp_path / "drafts.json").write_text(text, encoding="utf-8")
    return tmp_path


def test_two_loads_give_one_open_draft_with_the_three_cases():
    assert "load_demo: 1 drafts to check" in load()
    load()
    assert Draft.objects.count() == 1
    draft = the_draft(signed_in())
    unknown = ("name_not_matched", "name")
    lines = draft["lines"]
    assert [lines[i]["kind"] for i in (0, 3)] == ["lab_report", "lab_report"]
    assert codes(lines[BY_HAND]) == codes(lines[ALREADY]) == [unknown]
    assert codes(lines[NO_UNIT]) == [unknown, ("unit_missing", "unit")]


def test_the_draft_uses_only_markers_and_units_of_its_persona():
    top = json.loads((DEMO / "personas.json").read_text(encoding="utf-8"))
    [persona] = [p for p in top["personas"] if p["id"] == PERSONA]
    labs = {lab["loinc_code"]: lab for lab in persona["labs"]}
    load()
    lines = the_draft(signed_in())["lines"]
    assert lines[BY_HAND]["values"]["unit"] == labs[HBA1C]["ucum"]
    assert lines[ALREADY]["values"]["unit"] == labs[GLUCOSE]["ucum"]
    day = lines[3]["values"]["sample_date"]
    there = {p["date"]: p["value"] for p in labs[GLUCOSE]["points"]}
    assert there[day] == lines[ALREADY]["values"]["value"]
    assert labs[CRP]["ucum"] == "mg/L"


# scenario: agent-access::a-person-chooses-the-marker-of-a-result
def test_the_draft_is_corrected_confirmed_and_undone():
    load()
    api = signed_in()
    before = LabReport.objects.count()
    draft = choose(api, the_draft(api), HBA1C, BY_HAND)
    draft = choose(api, draft, CRP, NO_UNIT)
    draft = correct(api, draft, NO_UNIT, {"unit": "mg/L"})
    draft = choose(api, draft, GLUCOSE, ALREADY)
    assert not BiomarkerSynonym.objects.exists()
    asked = confirm(api, draft, BY_HAND, NO_UNIT, ALREADY, status=409)
    [row] = asked["duplicates"]
    assert row["line"] == draft["lines"][ALREADY]["id"]
    done = confirm(api, draft, BY_HAND, NO_UNIT)["confirmation"]
    [pk] = done["lab_reports"]
    found = [
        (code, str(value), unit) for code, value, unit in stored(lab_report(api, pk))
    ]
    assert found == [(HBA1C, "5.400000", "%"), (CRP, "0.900000", "mg/L")]
    undo(api, done["id"])
    assert LabReport.objects.count() == before


@pytest.mark.parametrize("state", ["corrected", "expired", "discarded", "confirmed"])
def test_a_load_puts_the_draft_back(state):
    load()
    api = signed_in()
    draft = choose(api, the_draft(api), HBA1C, BY_HAND)
    send(api, {"format": "biohackit-draft/1", "profile": {"height": "1"}})
    if state == "expired":
        expire(draft["id"])
    elif state == "discarded":
        api.delete(f"{URL}{draft['id']}/")
    elif state == "confirmed":
        confirm(api, draft, BY_HAND)
    load()
    fresh = the_draft(signed_in())
    assert (fresh["version"], fresh["warning_count"]) == (1, 4)
    assert not Confirmation.objects.exists()


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"synthetic": False}, "lacks the synthetic mark"),
        ({"note": "other"}, "lacks the synthetic mark"),
        ({"source": "x"}, "unknown key: source"),
        ({"drafts": {}}, "a drafts list"),
        ({"drafts": [{"persona": PERSONA}]}, "only a persona and a block"),
        ({"drafts": [{"persona": PERSONA, "block": {}}] * 2}, "more than one draft"),
        ({"drafts": [{"persona": "nobody", "block": {}}]}, "unknown personas: nobody"),
        ({"drafts": [{"persona": PERSONA, "block": {}}]}, "unknown_format format"),
    ],
)
def test_a_wrong_file_loads_nothing(tmp_path, changes, words):
    with pytest.raises(CommandError, match=words):
        load(edited(tmp_path, **changes))
    assert not User.objects.exists()


def test_without_the_file_the_personas_have_no_draft(tmp_path):
    shutil.copy(DEMO / "personas.json", tmp_path)
    assert "drafts" not in load(tmp_path)
    assert User.objects.count() == 3
    assert not Draft.objects.exists()

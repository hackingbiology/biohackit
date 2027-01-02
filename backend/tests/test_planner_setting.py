# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Within how many days a person groups tests (M05 b5 part 2). Names, codes and days are
invented. The shape of the answers is tested in test_contract_m05.py."""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from planning.models import PlannerSetting
from tests.test_committed_demo_dataset import DATASET
from tests.test_planning_inputs import NOON, marker, measure, person, protocol, result

PLAN = "/api/planner/plan/"
SETTING = "/api/planner/setting/"

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _one_day(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(timezone, "now", lambda: NOON)


def client_of(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def read(client: APIClient) -> Any:
    response = client.get(SETTING)
    assert response.status_code == 200, response.content
    return response.json()["window_days"]


def choose(client: APIClient, days: int) -> None:
    response = client.put(SETTING, {"window_days": days}, format="json")
    assert response.status_code == 200, response.content
    assert response.json() == {"window_days": days}


def planned(client: APIClient) -> dict[str, tuple[str, str]]:
    """The status and the due date of each test."""
    response = client.get(PLAN)
    assert response.status_code == 200, response.content
    return {
        item["analyte"]["loinc_code"]: (item["status"], item["due_on"])
        for item in response.json()["items"]
    }


def test_without_a_choice_the_answer_is_null_and_nothing_is_stored():
    client = client_of(person())
    assert read(client) is None
    assert not PlannerSetting.objects.exists()


def test_zero_is_a_choice_and_is_not_null():
    client = client_of(person())
    choose(client, 0)
    answer = read(client)
    assert answer is not None and answer == 0
    assert PlannerSetting.objects.get().window_days == 0


# scenario: measurement-planning::the-grouping-choice-is-kept
def test_the_choice_is_kept_for_its_owner_and_the_next_plan_uses_it():
    owner, other = person(), person("two")
    for user in (owner, other):
        protocol(
            user,
            measure("A", "efficacy", interval_days=30),
            measure("B", "efficacy", interval_days=30),
        )
        result(user, marker("A"), -25)  # due in 5 days
        result(user, marker("B"), -20)  # due in 10 days
    mine, theirs = client_of(owner), client_of(other)
    before = planned(mine)
    assert before == {
        "0000-A": ("planned", "2026-03-07"),
        "0000-B": ("planned", "2026-03-12"),
    }

    choose(mine, 7)

    assert read(mine) == 7
    # Only the status of the test inside the days changes, and no date.
    assert planned(mine) == {**before, "0000-A": ("coming_up", "2026-03-07")}
    assert read(theirs) is None
    assert planned(theirs) == before

    choose(theirs, 20)
    assert read(mine) == 7
    choose(mine, 0)
    assert planned(mine) == before
    assert read(theirs) == 20
    assert PlannerSetting.objects.count() == 2


@pytest.mark.parametrize(
    "value",
    [None, True, False, 1.5, 7.0, "7", "", -1, 367, 10**30, [7], {"days": 7}],
    ids=repr,
)
def test_a_value_that_is_not_a_whole_number_of_days_changes_nothing(value: Any):
    client = client_of(person())
    choose(client, 12)
    response = client.put(SETTING, {"window_days": value}, format="json")
    assert response.status_code == 400
    assert list(response.json()) == ["window_days"]
    assert read(client) == 12


@pytest.mark.parametrize(
    ("raw", "key"),
    [
        ("{}", "window_days"),
        ("[]", "detail"),
        ("7", "detail"),
        ("null", "detail"),
        ('"window_days"', "detail"),
        ('{"window_days": 7', "detail"),
        ('{"window_days": NaN}', "detail"),
        ('{"window_days": 7, "days": 7}', "detail"),
        ('{"days": 7}', "detail"),
        ('{"window_days": 7, "\\ud800": 7}', "detail"),
        ('{"window_days": 7, "\\u0000": 7}', "detail"),
        ('{"window_days": "\\u0000"}', "detail"),
    ],
)
def test_a_body_of_another_shape_changes_nothing(raw: str, key: str):
    client = client_of(person())
    choose(client, 12)
    response = client.put(SETTING, raw, content_type="application/json")
    assert response.status_code == 400
    body = response.json()
    assert list(body) == [key]
    assert isinstance(body[key], str) and body[key]
    assert read(client) == 12


def test_the_route_only_reads_and_replaces():
    client = client_of(person())
    for method in ("post", "patch", "delete"):
        answer = getattr(client, method)(SETTING, {"window_days": 7}, format="json")
        assert answer.status_code == 405


# --- two requests at once ---------------------------------------------------------------- #

ROUNDS = 10
_RACE = """
import json
import sys
import threading

import django

django.setup()

from django.core.management import call_command
from django.db import connection, connections

from accounts.models import User
from planning.models import PlannerSetting
from planning.services import choose_window_days

call_command("migrate", interactive=False, verbosity=0)
rounds = []
for number in range(int(sys.argv[1])):
    owner = User.objects.create_user(email=f"{number}@example.com", password=None)
    barrier = threading.Barrier(2)
    done = []

    def contend(days):
        barrier.wait()
        try:
            choose_window_days(owner, days)
            done.append(days)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=contend, args=(days,)) for days in (3, 9)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    stored = PlannerSetting.objects.filter(owner=owner)
    rounds.append([sorted(done), [row.window_days for row in stored]])
print(json.dumps({"vendor": connection.vendor, "rounds": rounds}))
"""


def test_two_choices_at_once_both_succeed_and_leave_one_row(tmp_path: Path):
    """On the default database of the site, a SQLite file, as in test_jobs_race.py."""
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env.update(
        DJANGO_SETTINGS_MODULE="biohackit.settings",
        BIOHACKIT_DATA_DIR=str(tmp_path),
        SECRET_KEY="test-only",
    )
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-c", _RACE, str(ROUNDS)],
        cwd=django_settings.BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    assert done.returncode == 0, done.stderr
    outcome = json.loads(done.stdout.splitlines()[-1])
    assert outcome["vendor"] == "sqlite"
    assert len(outcome["rounds"]) == ROUNDS
    for succeeded, stored in outcome["rounds"]:
        assert succeeded == [3, 9]
        assert stored in ([3], [9])


# --- the demo personas ------------------------------------------------------------------- #


# scenario: measurement-planning::the-grouping-choice-is-kept
def test_a_demo_persona_sets_the_grouping_and_a_new_load_keeps_it(
    settings: Any, monkeypatch: pytest.MonkeyPatch
):
    # After the last day of the file and the day its labels were read.
    load_day = datetime(2026, 12, 31, 12, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: load_day)
    settings.BIOHACKIT_DEMO_MODE = True
    settings.BIOHACKIT_DEMO_PASSWORD = "demo-pass-phrase-9"
    call_command("load_demo", personas=str(DATASET), verbosity=0)
    persona = APIClient().get("/api/demo/personas").json()[0]
    login = {"username": persona["username"], "password": persona["password"]}
    visitor = APIClient()
    assert visitor.post("/api/demo/login", login, format="json").status_code == 200
    assert read(visitor) is None
    before = planned(visitor)
    dated = {code for code, (status, _) in before.items() if status == "planned"}
    assert dated

    choose(visitor, 366)

    assert read(visitor) == 366
    after = planned(visitor)
    assert dated == {c for c, (status, _) in after.items() if status == "coming_up"}
    assert [due for _, due in after.values()] == [due for _, due in before.values()]

    # A new load replaces the reports and the protocol, not the choice (Q4048).
    call_command("load_demo", personas=str(DATASET), verbosity=0)
    again = client_of(User.objects.get(username=persona["username"]))
    assert read(again) == 366
    assert planned(again) == after

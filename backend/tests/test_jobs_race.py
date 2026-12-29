# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Two workers racing for one queued job run it once (x04 d2).

The race runs in a subprocess on a file SQLite database in a temporary data
directory (the default database of `biohackit serve`), whatever database the rest
of the test run uses: two threads call `run_one()` at the same moment, many times.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
ROUNDS = 25
TIMEOUT_SECONDS = 600
_RACE = """
import json
import sys
import threading

import django

django.setup()

from django.core.management import call_command
from django.db import connection, connections

from jobs import registry, worker

call_command("migrate", interactive=False, verbosity=0)
calls = []
registry.register("test.race", lambda payload: calls.append(payload["round"]))
rounds = []
for number in range(int(sys.argv[1])):
    job = registry.enqueue("test.race", {"round": number})
    barrier = threading.Barrier(2)
    ran = []

    def contend():
        barrier.wait()
        try:
            ran.append(worker.run_one())
        finally:
            connections.close_all()

    threads = [threading.Thread(target=contend) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    job.refresh_from_db()
    rounds.append([sorted(ran), job.status, job.attempts])
print(
    json.dumps(
        {
            "vendor": connection.vendor,
            "database": str(connection.settings_dict["NAME"]),
            "calls": calls,
            "rounds": rounds,
        }
    )
)
"""


# scenario: self-contained-runtime::a-job-is-claimed-by-one-worker-only
def test_two_threads_racing_for_one_job_run_it_once(tmp_path: Path) -> None:
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    env.update(
        DJANGO_SETTINGS_MODULE="biohackit.settings",
        BIOHACKIT_DATA_DIR=str(tmp_path),
        SECRET_KEY="test-only",
    )
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-c", _RACE, str(ROUNDS)],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=TIMEOUT_SECONDS,
    )
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.splitlines()[-1])
    assert result["vendor"] == "sqlite"
    assert Path(result["database"]) == tmp_path / "biohackit.sqlite3"
    assert result["calls"] == list(range(ROUNDS))  # each handler ran exactly once
    assert result["rounds"] == [[[False, True], "done", 1]] * ROUNDS

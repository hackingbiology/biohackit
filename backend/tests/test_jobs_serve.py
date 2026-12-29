# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`biohackit serve` runs the jobs table in a worker thread of its own process (x04 d2).

`serve` runs in this process with Django start-up, migration and the web server
replaced by stand-ins, as in test_cli_serve.py; the worker thread is the real one.
The test thread never touches the database while the worker thread may use it.
"""

import errno
import io
import socket
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from django.core.management import call_command

from biohackit import cli
from jobs import registry, worker
from jobs.models import Job, JobStatus

WAIT_SECONDS = 60

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def fast_empty_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty registry and a short pause between polls."""
    monkeypatch.setattr(registry, "_handlers", {})
    monkeypatch.setattr(worker, "POLL_INTERVAL_SECONDS", 0.05)


@pytest.fixture
def serving(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SimpleNamespace:
    """`serve` with a stand-in web server that runs `record.while_serving`."""
    record = SimpleNamespace(served=[], connects=[], while_serving=lambda: None)
    for name, value in {
        "BIOHACKIT_DATA_DIR": str(tmp_path / "data"),
        "SECRET_KEY": "test-only",
        "FRONTEND_URL": "http://localhost:3000",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(cli, "get_wsgi_application", lambda: "the-app")
    monkeypatch.setattr(cli, "call_command", lambda *args, **kwargs: None)

    def run_server(
        app: str, host: str, port: int, on_listening: Callable[[], None]
    ) -> None:
        record.served.append((app, host, port))
        on_listening()
        record.while_serving()

    monkeypatch.setattr(cli, "run_server", run_server)

    def connect(self: socket.socket, address: Any) -> None:
        record.connects.append(address)
        raise AssertionError(f"unexpected connection to {address}")

    monkeypatch.setattr(socket.socket, "connect", connect)
    return record


def _job_threads() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "biohackit-jobs"]


# scenario: self-contained-runtime::queued-job-runs-in-the-serve-process
def test_a_queued_job_is_run_by_the_worker_thread_of_serve(
    serving: SimpleNamespace,
) -> None:
    ran = threading.Event()
    seen: list[tuple[Mapping[str, Any], str, bool]] = []

    def handler(payload: Mapping[str, Any]) -> None:
        thread = threading.current_thread()
        seen.append((payload, thread.name, thread.daemon))
        ran.set()

    registry.register("test.serve", handler)

    def while_serving() -> None:
        assert len(_job_threads()) == 1
        registry.enqueue("test.serve", {"report": 7})
        assert ran.wait(WAIT_SECONDS)

    serving.while_serving = while_serving
    assert cli.main(["serve", "--no-browser"]) == 0
    assert serving.served == [("the-app", cli.DEFAULT_HOST, cli.DEFAULT_PORT)]
    assert seen == [({"report": 7}, "biohackit-jobs", True)]
    assert seen[0][1] != threading.current_thread().name
    assert _job_threads() == []  # the worker stops with the server
    job = Job.objects.get()
    assert (job.status, job.attempts, job.last_error) == (JobStatus.DONE, 1, "")
    assert job.started_at is not None and job.finished_at is not None
    assert serving.connects == []  # no broker, no other service


# scenario: self-contained-runtime::job-interrupted-by-a-stop-runs-again-after-restart
def test_serve_runs_again_a_job_left_running_by_the_last_stop(
    serving: SimpleNamespace,
) -> None:
    ran = threading.Event()
    registry.register("test.serve", lambda payload: ran.set())
    registry.enqueue("test.serve", {})
    assert worker.claim(worker.timezone.now()) is not None  # ... then the process died
    assert Job.objects.get().status == JobStatus.RUNNING
    serving.while_serving = lambda: ran.wait(WAIT_SECONDS)
    assert cli.main(["serve", "--no-browser"]) == 0
    job = Job.objects.get()
    assert ran.is_set()
    assert (job.status, job.attempts) == (JobStatus.DONE, 2)


# scenario: self-contained-runtime::failed-job-is-retried-then-marked-failed
def test_the_worker_thread_survives_a_failing_job_and_runs_the_next(
    serving: SimpleNamespace,
) -> None:
    ran = threading.Event()

    def boom(payload: Mapping[str, Any]) -> None:
        raise ValueError("boom")

    registry.register("test.boom", boom)
    registry.register("test.good", lambda payload: ran.set())
    bad = registry.enqueue("test.boom", {})
    Job.objects.filter(pk=bad.pk).update(max_attempts=1)
    good = registry.enqueue("test.good", {})
    serving.while_serving = lambda: ran.wait(WAIT_SECONDS)
    assert cli.main(["serve", "--no-browser"]) == 0
    bad.refresh_from_db()
    good.refresh_from_db()
    assert (bad.status, bad.attempts) == (JobStatus.FAILED, 1)
    assert bad.last_error == "ValueError: boom"
    assert (good.status, good.attempts) == (JobStatus.DONE, 1)


# scenario: self-contained-runtime::failed-job-is-retried-then-marked-failed
@pytest.mark.parametrize(
    ("raised", "status", "error"),
    [
        (SystemExit(3), JobStatus.QUEUED, "SystemExit: 3"),
        (KeyboardInterrupt(), JobStatus.FAILED, worker.INTERRUPTED),
    ],
    ids=["exit", "interrupt"],
)
def test_the_worker_thread_survives_a_handler_that_exits_or_interrupts(
    serving: SimpleNamespace,
    raised: BaseException,
    status: JobStatus,
    error: str,
) -> None:
    """Nothing starts the thread again, so no handler may end it."""
    ran = threading.Event()
    alive: list[bool] = []

    def leave(payload: Mapping[str, Any]) -> None:
        raise raised

    registry.register("test.leave", leave)
    registry.register("test.good", lambda payload: ran.set())
    bad = registry.enqueue("test.leave", {})
    Job.objects.filter(pk=bad.pk).update(max_attempts=2)
    good = registry.enqueue("test.good", {})

    def while_serving() -> None:
        assert ran.wait(WAIT_SECONDS)
        alive.extend(thread.is_alive() for thread in _job_threads())

    serving.while_serving = while_serving
    assert cli.main(["serve", "--no-browser"]) == 0
    assert alive == [True]
    bad.refresh_from_db()
    good.refresh_from_db()
    # An exit is a failed attempt (retried after the delay); an interrupt is
    # queued again at once, so both attempts ran before the next job.
    assert (bad.status, bad.last_error) == (status, error)
    assert (good.status, good.attempts) == (JobStatus.DONE, 1)


def test_no_jobs_starts_no_worker(serving: SimpleNamespace) -> None:
    ran = threading.Event()
    registry.register("test.serve", lambda payload: ran.set())
    registry.enqueue("test.serve", {})
    during: list[int] = []
    serving.while_serving = lambda: during.append(len(_job_threads()))
    assert cli.main(["serve", "--no-browser", "--no-jobs"]) == 0
    assert during == [0]
    assert not ran.is_set()
    assert Job.objects.get().status == JobStatus.QUEUED


def test_the_worker_stops_when_the_server_fails(serving: SimpleNamespace) -> None:
    def fail() -> None:
        assert len(_job_threads()) == 1
        raise cli.ServerUnavailableError

    serving.while_serving = fail
    assert cli.main(["serve", "--no-browser"]) == 1
    assert _job_threads() == []


def test_a_start_that_finds_the_port_taken_leaves_the_jobs_alone(
    serving: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The `serve` that holds the port may be running this job right now."""
    ran = threading.Event()
    registry.register("test.serve", lambda payload: ran.set())
    registry.enqueue("test.serve", {})
    assert worker.claim(worker.timezone.now()) is not None  # the other process
    registry.enqueue("test.serve", {})

    def run_server(*args: object) -> None:
        raise OSError(errno.EADDRINUSE, "Address already in use")

    monkeypatch.setattr(cli, "run_server", run_server)
    assert cli.main(["serve", "--no-browser"]) == 1
    assert "is already used" in capsys.readouterr().err
    assert _job_threads() == []
    assert not ran.is_set()
    statuses = list(Job.objects.order_by("pk").values_list("status", "attempts"))
    assert statuses == [(JobStatus.RUNNING, 1), (JobStatus.QUEUED, 0)]


# scenario: self-contained-runtime::job-interrupted-by-a-stop-runs-again-after-restart
def test_run_jobs_stopped_by_ctrl_c_runs_the_job_again_at_a_plain_restart() -> None:
    """No `--recover` and no `biohackit serve` in between."""
    outcomes: list[BaseException | None] = [KeyboardInterrupt(), None]
    runs: list[int] = []

    def handler(payload: Mapping[str, Any]) -> None:
        runs.append(len(runs) + 1)
        outcome = outcomes.pop(0)
        if outcome is not None:
            raise outcome

    registry.register("test.kind", handler)
    registry.enqueue("test.kind", {})
    out = io.StringIO()
    call_command("run_jobs", stdout=out)  # stopped by Ctrl+C inside the handler
    assert out.getvalue() == "Stopped.\n"
    job = Job.objects.get()
    assert (job.status, job.attempts) == (JobStatus.QUEUED, 1)
    call_command("run_jobs", "--once", stdout=out)  # the plain restart
    job.refresh_from_db()
    assert (job.status, job.attempts, runs) == (JobStatus.DONE, 2, [1, 2])


def test_stop_waits_for_the_thread_and_start_can_run_again() -> None:
    first = worker.start()
    assert first.thread.daemon and first.thread.is_alive()
    first.stop()
    assert first.stop_event.is_set() and not first.thread.is_alive()
    second = worker.start()
    second.stop()
    assert not second.thread.is_alive()

# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The jobs table, the registry of handlers and `run_one` (x04 d2), on one thread."""

import io
import logging
import os
import signal
import threading
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

import pytest
from django.core.management import call_command
from django.db import OperationalError
from django.utils import timezone

from jobs import registry, worker
from jobs.models import DEFAULT_MAX_ATTEMPTS, Job, JobStatus

WAIT_SECONDS = 60

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def handlers(monkeypatch: pytest.MonkeyPatch) -> dict[str, registry.Handler]:
    """An empty registry for each test; no feature handler leaks in or out."""
    empty: dict[str, registry.Handler] = {}
    monkeypatch.setattr(registry, "_handlers", empty)
    return empty


class Recorder:
    """A handler that keeps the payloads it was called with."""

    def __init__(self) -> None:
        self.payloads: list[Mapping[str, Any]] = []

    def __call__(self, payload: Mapping[str, Any]) -> None:
        self.payloads.append(payload)


def _boom(payload: Mapping[str, Any]) -> None:
    raise ValueError(f"boom {payload['n']}")


def _make_due(job: Job) -> None:
    Job.objects.filter(pk=job.pk).update(run_after=timezone.now())


def test_enqueue_of_an_unregistered_kind_is_refused() -> None:
    with pytest.raises(registry.UnknownJobKindError, match="'nobody.home'") as caught:
        registry.enqueue("nobody.home", {})
    assert caught.value.kind == "nobody.home"
    assert not Job.objects.exists()


def test_a_kind_has_one_handler() -> None:
    first = Recorder()
    registry.register("test.kind", first)
    registry.register("test.kind", first)  # the same handler again is harmless
    with pytest.raises(ValueError, match="'test.kind' already has another handler"):
        registry.register("test.kind", Recorder())
    assert registry.handler_for("test.kind") is first


def test_enqueue_stores_a_queued_job() -> None:
    registry.register("test.kind", Recorder())
    payload = {"report": 7}
    before = timezone.now()
    job = registry.enqueue("test.kind", payload)
    payload["report"] = 8  # the stored payload is a copy
    stored = Job.objects.get()
    assert stored.pk == job.pk
    assert (stored.kind, stored.payload, stored.status) == (
        "test.kind",
        {"report": 7},
        JobStatus.QUEUED,
    )
    assert (stored.attempts, stored.max_attempts) == (0, DEFAULT_MAX_ATTEMPTS)
    assert before <= stored.run_after <= timezone.now()
    assert (stored.started_at, stored.finished_at, stored.last_error) == (
        None,
        None,
        "",
    )
    assert str(stored) == f"test.kind #{stored.pk} (queued)"


def test_run_one_runs_the_handler_and_marks_the_job_done() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    job = registry.enqueue("test.kind", {"report": 7})
    before = timezone.now()
    assert worker.run_one() is True
    job.refresh_from_db()
    assert recorder.payloads == [{"report": 7}]
    assert (job.status, job.attempts, job.last_error) == (JobStatus.DONE, 1, "")
    assert job.started_at is not None and job.finished_at is not None
    assert before <= job.started_at <= job.finished_at <= timezone.now()
    assert worker.run_one() is False
    assert recorder.payloads == [{"report": 7}]


def test_a_job_is_not_run_before_its_time() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    later = timezone.now() + timedelta(hours=1)
    job = registry.enqueue("test.kind", {}, run_after=later)
    assert job.run_after == later
    assert worker.run_one() is False
    job.refresh_from_db()
    assert (job.status, job.attempts, recorder.payloads) == (JobStatus.QUEUED, 0, [])
    assert worker.claim(later) is not None  # due exactly at its time


def test_the_oldest_due_job_runs_first() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    now = timezone.now()
    registry.enqueue("test.kind", {"n": 2}, run_after=now - timedelta(minutes=1))
    registry.enqueue("test.kind", {"n": 1}, run_after=now - timedelta(minutes=2))
    registry.enqueue("test.kind", {"n": 3}, run_after=now - timedelta(minutes=1))
    assert worker.run_due() == 3
    assert [p["n"] for p in recorder.payloads] == [1, 2, 3]
    assert worker.run_due() == 0


# scenario: self-contained-runtime::failed-job-is-retried-then-marked-failed
def test_a_failing_job_is_retried_then_marked_failed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    registry.register("test.boom", _boom)
    good = Recorder()
    registry.register("test.good", good)
    job = registry.enqueue("test.boom", {"n": 1})
    assert job.max_attempts == 3
    for attempt in (1, 2):
        before = timezone.now()
        with caplog.at_level(logging.ERROR, logger="jobs.worker"):
            assert worker.run_one() is True
        job.refresh_from_db()
        assert (job.status, job.attempts) == (JobStatus.QUEUED, attempt)
        assert job.last_error == "ValueError: boom 1"
        assert job.finished_at is None
        assert job.run_after >= before + worker.RETRY_DELAY
        assert job.run_after <= timezone.now() + worker.RETRY_DELAY
        assert worker.run_one() is False  # not before the delay has passed
        _make_due(job)
    assert f"Job {job.pk} (test.boom) failed." in caplog.text
    before = timezone.now()
    assert worker.run_one() is True
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.FAILED, 3)
    assert job.last_error == "ValueError: boom 1"
    assert job.finished_at is not None and job.finished_at >= before
    _make_due(job)
    assert worker.run_one() is False  # a failed job is never run again
    # The worker goes on to the next job.
    following = registry.enqueue("test.good", {"n": 2})
    assert worker.run_one() is True
    following.refresh_from_db()
    assert (following.status, good.payloads) == (JobStatus.DONE, [{"n": 2}])


def test_a_job_that_succeeds_on_a_later_attempt_is_done() -> None:
    outcomes = iter([ValueError("first time"), None])

    def flaky(payload: Mapping[str, Any]) -> None:
        outcome = next(outcomes)
        if outcome is not None:
            raise outcome

    registry.register("test.flaky", flaky)
    job = registry.enqueue("test.flaky", {})
    assert worker.run_one() is True
    _make_due(job)
    assert worker.run_one() is True
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.DONE, 2)
    assert job.last_error == "ValueError: first time"  # kept as history
    assert job.finished_at is not None


def test_the_stored_error_text_is_bounded() -> None:
    def verbose(payload: Mapping[str, Any]) -> None:
        raise RuntimeError("x" * (worker.MAX_ERROR_LENGTH * 2))

    registry.register("test.verbose", verbose)
    job = registry.enqueue("test.verbose", {})
    Job.objects.filter(pk=job.pk).update(max_attempts=1)
    assert worker.run_one() is True
    job.refresh_from_db()
    assert job.status == JobStatus.FAILED
    assert len(job.last_error) == worker.MAX_ERROR_LENGTH
    assert job.last_error.startswith("RuntimeError: xxx")


def test_a_job_whose_handler_is_gone_fails_like_any_other(
    handlers: dict[str, registry.Handler],
) -> None:
    registry.register("test.gone", Recorder())
    job = registry.enqueue("test.gone", {})
    Job.objects.filter(pk=job.pk).update(max_attempts=1)
    handlers.clear()
    assert worker.run_one() is True
    job.refresh_from_db()
    assert job.status == JobStatus.FAILED
    assert job.last_error == (
        "UnknownJobKindError: No handler is registered for the job kind 'test.gone'."
    )


# scenario: self-contained-runtime::job-interrupted-by-a-stop-runs-again-after-restart
def test_recover_queues_an_interrupted_job_and_it_runs_again() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    interrupted = registry.enqueue("test.kind", {"n": 1})
    assert worker.claim(timezone.now()) is not None  # ... and then the process stops
    exhausted = registry.enqueue("test.kind", {"n": 2})
    Job.objects.filter(pk=exhausted.pk).update(
        status=JobStatus.RUNNING, attempts=3, max_attempts=3
    )
    done = registry.enqueue("test.kind", {"n": 3})
    Job.objects.filter(pk=done.pk).update(status=JobStatus.DONE)
    before = timezone.now()
    assert worker.recover() == 1
    interrupted.refresh_from_db()
    exhausted.refresh_from_db()
    done.refresh_from_db()
    assert (interrupted.status, interrupted.attempts) == (JobStatus.QUEUED, 1)
    assert (exhausted.status, exhausted.last_error) == (
        JobStatus.FAILED,
        worker.INTERRUPTED,
    )
    assert exhausted.finished_at is not None and exhausted.finished_at >= before
    assert done.status == JobStatus.DONE
    assert worker.run_due() == 1
    interrupted.refresh_from_db()
    assert (interrupted.status, interrupted.attempts) == (JobStatus.DONE, 2)
    assert recorder.payloads == [{"n": 1}]
    assert worker.recover() == 0


# scenario: self-contained-runtime::a-job-is-claimed-by-one-worker-only
def test_a_job_another_worker_took_first_is_not_claimed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The conditional UPDATE decides; the two-thread race is in test_jobs_race.py."""
    registry.register("test.kind", Recorder())
    job = registry.enqueue("test.kind", {})
    now = timezone.now()
    seen_by_both = Job.objects.get(pk=job.pk)
    assert worker._take(seen_by_both, now) is True
    assert worker._take(seen_by_both, now) is False
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.RUNNING, 1)
    # A worker that still sees the job as queued loses the claim and finds no other.
    stale = iter([seen_by_both, None])
    monkeypatch.setattr(worker, "_next_due", lambda now: next(stale))
    assert worker.claim(now) is None
    job.refresh_from_db()
    assert job.attempts == 1


def test_the_result_of_a_job_no_longer_running_is_not_stored() -> None:
    """A job queued again by recover() while its handler ran keeps its new state."""

    def requeued_meanwhile(payload: Mapping[str, Any]) -> None:
        assert worker.recover() == 1

    registry.register("test.kind", requeued_meanwhile)
    job = registry.enqueue("test.kind", {})
    assert worker.run_one() is True
    job.refresh_from_db()
    assert (job.status, job.finished_at) == (JobStatus.QUEUED, None)


def test_an_interrupted_handler_does_not_leave_the_job_running() -> None:
    """Ctrl+C in `manage.py run_jobs`: no later `--recover` is needed."""

    def interrupted(payload: Mapping[str, Any]) -> None:
        raise KeyboardInterrupt

    registry.register("test.kind", interrupted)
    job = registry.enqueue("test.kind", {})
    Job.objects.filter(pk=job.pk).update(max_attempts=2)
    with pytest.raises(KeyboardInterrupt):
        worker.run_one()
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.QUEUED, 1)
    assert (job.finished_at, job.last_error) == (None, "")
    before = timezone.now()
    with pytest.raises(KeyboardInterrupt):  # due at once, and now the last attempt
        worker.run_one()
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.FAILED, 2)
    assert job.last_error == worker.INTERRUPTED
    assert job.finished_at is not None and job.finished_at >= before
    assert not Job.objects.filter(status=JobStatus.RUNNING).exists()


def _fail_first_write(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The first write of an outcome raises 'database is locked'; later ones work."""
    real = worker._running
    calls: list[str] = []

    def running(job: Job) -> Any:
        calls.append("write")
        if len(calls) == 1:
            raise OperationalError("database is locked")
        return real(job)

    monkeypatch.setattr(worker, "_running", running)
    monkeypatch.setattr(worker, "_unsaved", [])
    return calls


def test_an_outcome_that_could_not_be_written_is_written_by_the_next_step(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    job = registry.enqueue("test.kind", {"n": 1})
    calls = _fail_first_write(monkeypatch)
    with caplog.at_level(logging.ERROR, logger="jobs.worker"):
        assert worker._poll() is False  # the handler ran, the DONE write failed
    assert "The jobs table could not be read or written." in caplog.text
    job.refresh_from_db()
    assert job.status == JobStatus.RUNNING
    finished = worker._unsaved[0][1]["finished_at"]
    assert worker._poll() is False  # writes the kept outcome; no other job is due
    job.refresh_from_db()
    assert (job.status, job.attempts, job.finished_at) == (JobStatus.DONE, 1, finished)
    assert recorder.payloads == [{"n": 1}]  # the handler did not run again
    assert (calls, worker._unsaved) == (["write", "write"], [])


def test_a_failure_that_could_not_be_written_keeps_its_error_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry.register("test.boom", _boom)
    job = registry.enqueue("test.boom", {"n": 1})
    _fail_first_write(monkeypatch)
    with pytest.raises(OperationalError):
        worker.run_one()
    assert worker.run_one() is False
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.QUEUED, 1)
    assert job.last_error == "ValueError: boom 1"


def test_a_kept_outcome_waits_while_the_database_still_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry.register("test.kind", Recorder())
    job = registry.enqueue("test.kind", {})
    kept = (job, {"status": JobStatus.DONE})
    monkeypatch.setattr(worker, "_unsaved", [kept])

    def locked(job: Job) -> Any:
        raise OperationalError("database is locked")

    monkeypatch.setattr(worker, "_running", locked)
    assert worker._poll() is False
    assert worker._unsaved == [kept]  # still kept, and no new job was claimed
    job.refresh_from_db()
    assert job.status == JobStatus.QUEUED


def test_a_kept_outcome_does_not_overwrite_a_later_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The job was queued again and claimed again before the outcome was written."""
    registry.register("test.kind", Recorder())
    registry.enqueue("test.kind", {})
    first = worker.claim(timezone.now())
    assert first is not None
    assert worker.recover() == 1
    second = worker.claim(timezone.now())
    assert second is not None and second.attempts == 2
    monkeypatch.setattr(worker, "_unsaved", [(first, {"status": JobStatus.DONE})])
    worker.store_unsaved()
    second.refresh_from_db()
    assert (second.status, worker._unsaved) == (JobStatus.RUNNING, [])


def test_an_interrupt_goes_on_when_the_job_cannot_be_queued_again(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def interrupted(payload: Mapping[str, Any]) -> None:
        raise KeyboardInterrupt

    registry.register("test.kind", interrupted)
    job = registry.enqueue("test.kind", {})
    _fail_first_write(monkeypatch)
    with (
        caplog.at_level(logging.ERROR, logger="jobs.worker"),
        pytest.raises(KeyboardInterrupt),
    ):
        worker.run_one()
    assert f"Job {job.pk} (test.kind) could not be queued again." in caplog.text


def test_a_database_error_does_not_stop_the_worker(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def locked() -> bool:
        raise OperationalError("database is locked")

    monkeypatch.setattr(worker, "run_one", locked)
    with caplog.at_level(logging.ERROR, logger="jobs.worker"):
        assert worker._poll() is False
    assert "The jobs table could not be read or written." in caplog.text


def test_an_unexpected_error_does_not_stop_the_worker(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def broken() -> bool:
        raise RuntimeError("not a handler error")

    monkeypatch.setattr(worker, "run_one", broken)
    with caplog.at_level(logging.ERROR, logger="jobs.worker"):
        assert worker._poll() is False
    assert "A step of the jobs worker failed." in caplog.text


def test_an_interrupt_stops_the_worker_on_the_main_thread_only(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def interrupted() -> bool:
        raise KeyboardInterrupt

    monkeypatch.setattr(worker, "run_one", interrupted)
    with pytest.raises(KeyboardInterrupt):  # `manage.py run_jobs` and Ctrl+C
        worker._poll()
    results: list[bool] = []
    thread = threading.Thread(target=lambda: results.append(worker._poll()))
    with caplog.at_level(logging.ERROR, logger="jobs.worker"):
        thread.start()
        thread.join()
    assert results == [False]
    assert "A job interrupted the jobs worker thread." in caplog.text


# scenario: self-contained-runtime::failed-job-is-retried-then-marked-failed
def test_a_handler_that_exits_has_failed_and_nothing_exits() -> None:
    def leave(payload: Mapping[str, Any]) -> None:
        raise SystemExit("no more work")

    registry.register("test.kind", leave)
    job = registry.enqueue("test.kind", {})
    Job.objects.filter(pk=job.pk).update(max_attempts=1)
    assert worker.run_one() is True
    job.refresh_from_db()
    assert (job.status, job.attempts) == (JobStatus.FAILED, 1)
    assert job.last_error == "SystemExit: no more work"


def test_poll_runs_a_due_job() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    registry.enqueue("test.kind", {"n": 1})
    assert worker._poll() is True
    assert worker._poll() is False
    assert recorder.payloads == [{"n": 1}]


def test_run_jobs_once_runs_the_due_jobs_and_exits() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    registry.enqueue("test.kind", {"n": 1})
    registry.enqueue("test.kind", {"n": 2})
    out = io.StringIO()
    call_command("run_jobs", "--once", stdout=out)
    assert out.getvalue() == "Jobs run: 2\n"
    assert [p["n"] for p in recorder.payloads] == [1, 2]
    assert not Job.objects.exclude(status=JobStatus.DONE).exists()


def test_run_jobs_recover_queues_interrupted_jobs_first() -> None:
    recorder = Recorder()
    registry.register("test.kind", recorder)
    registry.enqueue("test.kind", {"n": 1})
    assert worker.claim(timezone.now()) is not None
    out = io.StringIO()
    call_command("run_jobs", "--once", "--recover", stdout=out)
    assert out.getvalue() == "Jobs queued again: 1\nJobs run: 1\n"
    assert recorder.payloads == [{"n": 1}]


def test_run_jobs_without_once_keeps_running_until_interrupted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[bool, float]] = []

    def run_until(stop: threading.Event, interval: float) -> None:
        calls.append((stop.is_set(), interval))
        raise KeyboardInterrupt

    monkeypatch.setattr(worker, "run_until", run_until)
    out = io.StringIO()
    call_command("run_jobs", stdout=out)
    assert calls == [(False, worker.POLL_INTERVAL_SECONDS)]
    assert out.getvalue() == "Stopped.\n"


def test_run_jobs_stops_after_the_running_job_on_a_termination_signal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = signal.getsignal(signal.SIGTERM)
    seen: list[bool] = []

    def run_until(stop: threading.Event, interval: float) -> None:
        seen.append(stop.is_set())
        os.kill(os.getpid(), signal.SIGTERM)
        assert stop.wait(WAIT_SECONDS)  # the signal only asks the loop to stop
        seen.append(stop.is_set())

    monkeypatch.setattr(worker, "run_until", run_until)
    out = io.StringIO()
    call_command("run_jobs", stdout=out)
    assert seen == [False, True]
    assert out.getvalue() == "Stopped.\n"
    assert signal.getsignal(signal.SIGTERM) is before


def test_run_jobs_installs_no_signal_handler_outside_the_main_thread() -> None:
    from jobs.management.commands.run_jobs import stop_on_sigterm

    before = signal.getsignal(signal.SIGTERM)
    during: list[object] = []

    def enter() -> None:
        with stop_on_sigterm(threading.Event()):
            during.append(signal.getsignal(signal.SIGTERM))

    thread = threading.Thread(target=enter)
    thread.start()
    thread.join(WAIT_SECONDS)
    assert during == [before]


def test_the_defaults_are_the_recorded_ones() -> None:
    """Q1520-Q1522, Q1525: changing a default is a decision, not a side effect."""
    assert worker.POLL_INTERVAL_SECONDS == 5.0
    assert DEFAULT_MAX_ATTEMPTS == 3
    assert worker.RETRY_DELAY == timedelta(minutes=1)
    assert worker.STOP_TIMEOUT_SECONDS == 5.0

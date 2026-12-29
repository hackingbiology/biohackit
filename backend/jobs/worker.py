# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The worker of the jobs table (x04 d2).

``run_one`` is the one code path that runs a job; the thread started by
``biohackit serve`` and ``manage.py run_jobs`` both call it. A job is claimed with
a conditional UPDATE (``status = queued`` in the filter), which every database
runs atomically, so no row lock (``select_for_update``) is needed.
"""

import logging
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from django.db import DatabaseError, close_old_connections, connections
from django.db.models import F, QuerySet
from django.utils import timezone

from jobs.models import Job, JobStatus
from jobs.registry import handler_for

POLL_INTERVAL_SECONDS = 5.0  # pause when no job is due (Q1520)
RETRY_DELAY = timedelta(minutes=1)  # wait before a failed job is tried again (Q1522)
STOP_TIMEOUT_SECONDS = 5.0  # how long a stop waits for the running job (Q1525)
MAX_ERROR_LENGTH = 2000  # characters of error text kept on the job
INTERRUPTED = "The application stopped while this job was running."

logger = logging.getLogger(__name__)

# Outcomes of finished jobs that a database error kept from being written.
_unsaved: list[tuple[Job, dict[str, Any]]] = []
_unsaved_lock = threading.Lock()


def _next_due(now: datetime) -> Job | None:
    """The oldest queued job whose time has come."""
    return (
        Job.objects.filter(status=JobStatus.QUEUED, run_after__lte=now)
        .order_by("run_after", "pk")
        .first()
    )


def _take(job: Job, now: datetime) -> bool:
    """Mark ``job`` running; False when another worker took it first."""
    taken = Job.objects.filter(pk=job.pk, status=JobStatus.QUEUED).update(
        status=JobStatus.RUNNING, started_at=now, attempts=F("attempts") + 1
    )
    return taken == 1


def claim(now: datetime) -> Job | None:
    """Take the oldest due job for this worker, or None when no job is due."""
    while (job := _next_due(now)) is not None:
        if _take(job, now):
            job.refresh_from_db()
            return job
    return None


def _running(job: Job) -> QuerySet[Job]:
    """The row of ``job`` while this attempt still owns it."""
    return Job.objects.filter(
        pk=job.pk, status=JobStatus.RUNNING, attempts=job.attempts
    )


def _store(job: Job, fields: dict[str, Any]) -> None:
    """Write the outcome of ``job``; one that cannot be written is kept for later."""
    try:
        _running(job).update(**fields)
    except DatabaseError:
        with _unsaved_lock:
            _unsaved.append((job, fields))
        raise


def store_unsaved() -> None:
    """Write the outcomes that an earlier database error left unwritten."""
    with _unsaved_lock:
        while _unsaved:
            job, fields = _unsaved[0]
            _running(job).update(**fields)
            del _unsaved[0]


def _failure(job: Job, error: Exception | SystemExit) -> dict[str, Any]:
    """Queue the job again after a delay, or mark it failed when no attempt is left."""
    now = timezone.now()
    text = f"{type(error).__name__}: {error}"[:MAX_ERROR_LENGTH]
    if job.attempts < job.max_attempts:
        return {
            "status": JobStatus.QUEUED,
            "run_after": now + RETRY_DELAY,
            "last_error": text,
        }
    return {"status": JobStatus.FAILED, "finished_at": now, "last_error": text}


def _interruption(job: Job) -> dict[str, Any]:
    """Queue the job again at once, or mark it failed when no attempt is left."""
    if job.attempts < job.max_attempts:
        return {"status": JobStatus.QUEUED}
    return {
        "status": JobStatus.FAILED,
        "finished_at": timezone.now(),
        "last_error": INTERRUPTED,
    }


def _store_interruption(job: Job) -> None:
    """Never raises: the interrupt that cut the handler short must go on."""
    try:
        _store(job, _interruption(job))
    except DatabaseError:
        logger.exception("Job %s (%s) could not be queued again.", job.pk, job.kind)


def run_one() -> bool:
    """Run the oldest due job; False when no job is due.

    An error raised by the handler is stored on the job and never raised here; a
    handler that asks the process to exit (``SystemExit``) has failed in the same
    way, and nothing exits. Any other interrupt (Ctrl+C) is raised again after the
    job has left ``running``.
    A database error while the outcome is written is raised; the outcome is kept
    and written by the next call.
    """
    store_unsaved()
    job = claim(timezone.now())
    if job is None:
        return False
    try:
        handler_for(job.kind)(job.payload)
    except (Exception, SystemExit) as error:  # noqa: BLE001 - belongs on the job
        logger.exception("Job %s (%s) failed.", job.pk, job.kind)
        _store(job, _failure(job, error))
    except BaseException:
        _store_interruption(job)
        raise
    else:
        _store(job, {"status": JobStatus.DONE, "finished_at": timezone.now()})
    return True


def run_due() -> int:
    """Run every job that is due now; returns how many were run."""
    count = 0
    while run_one():
        count += 1
    return count


def recover() -> int:
    """Queue again the jobs left running by a stopped process; returns how many.

    A job that had already used all its attempts is marked failed instead. Call
    this only when no other worker uses the same database: a job that another
    worker is running right now would be run twice.
    """
    running = Job.objects.filter(status=JobStatus.RUNNING)
    running.filter(attempts__gte=F("max_attempts")).update(
        status=JobStatus.FAILED, finished_at=timezone.now(), last_error=INTERRUPTED
    )
    return running.update(status=JobStatus.QUEUED)


def _poll() -> bool:
    """One worker step; an error is logged and counts as 'nothing to do'.

    Nothing that a step raises may end the worker thread, because nothing starts
    it again. Only on the main thread (``manage.py run_jobs``) does an interrupt
    such as Ctrl+C go on and stop the worker.
    """
    try:
        return run_one()
    except DatabaseError:
        logger.exception("The jobs table could not be read or written.")
    except Exception:  # noqa: BLE001 - last resort: the worker must keep running
        logger.exception("A step of the jobs worker failed.")
    except BaseException:
        if threading.current_thread() is threading.main_thread():
            raise
        logger.exception("A job interrupted the jobs worker thread.")
    return False


def run_until(stop: threading.Event, interval: float) -> None:
    """Run due jobs until ``stop`` is set, pausing ``interval`` seconds when idle.

    For a thread or a command of its own, not for code inside a transaction: a
    broken or expired database connection is replaced before each step.
    """
    try:
        while not stop.is_set():
            close_old_connections()
            if not _poll():
                stop.wait(interval)
    finally:
        connections.close_all()  # the connections of this thread only


@dataclass(frozen=True)
class Worker:
    """A started worker thread and the way to stop it."""

    thread: threading.Thread
    stop_event: threading.Event

    def stop(self, timeout: float = STOP_TIMEOUT_SECONDS) -> None:
        """Ask the thread to stop and wait for it, at most ``timeout`` seconds."""
        self.stop_event.set()
        self.thread.join(timeout)


def start() -> Worker:
    """Start one daemon worker thread in this process."""
    stop_event = threading.Event()
    thread = threading.Thread(
        target=run_until,
        args=(stop_event, POLL_INTERVAL_SECONDS),
        name="biohackit-jobs",
        daemon=True,
    )
    thread.start()
    return Worker(thread, stop_event)

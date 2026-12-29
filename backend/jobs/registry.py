# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Job kinds and their handlers (x04 d2).

An app registers its handlers when it is loaded (``AppConfig.ready``), so the same
kinds are known to ``biohackit serve`` and to ``manage.py run_jobs``.

A handler receives the payload stored with the job. It must be safe to run more
than once: a stop of the process can interrupt it at any point and it then runs
again. Keep payloads small (identifiers, not the data itself).
"""

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

from jobs.models import Job

Handler = Callable[[Mapping[str, Any]], None]

_handlers: dict[str, Handler] = {}


class UnknownJobKindError(LookupError):
    """No handler is registered for this kind of job."""

    def __init__(self, kind: str) -> None:
        super().__init__(f"No handler is registered for the job kind '{kind}'.")
        self.kind = kind


def register(kind: str, handler: Handler) -> None:
    """Make ``handler`` run the jobs of ``kind``; a kind has one handler."""
    if _handlers.get(kind, handler) is not handler:
        raise ValueError(f"The job kind '{kind}' already has another handler.")
    _handlers[kind] = handler


def handler_for(kind: str) -> Handler:
    try:
        return _handlers[kind]
    except KeyError:
        raise UnknownJobKindError(kind) from None


def enqueue(
    kind: str, payload: Mapping[str, Any], run_after: datetime | None = None
) -> Job:
    """Store a job to run as soon as possible, or not before ``run_after``."""
    handler_for(kind)
    job = Job(kind=kind, payload=dict(payload))
    if run_after is not None:
        job.run_after = run_after
    job.save()
    return job

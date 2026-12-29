# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py run_jobs [--once] [--recover]` (x04 d2).

For instances that do not use `biohackit serve` (which runs the jobs itself): the
same worker code, started as a command.
"""

import signal
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from jobs import worker


@contextmanager
def stop_on_sigterm(stop: threading.Event) -> Iterator[None]:
    """A termination signal lets the running job finish, then the worker stops.

    Signal handlers belong to the main thread; elsewhere nothing is installed.
    """
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous = signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


class Command(BaseCommand):
    help = (
        "Run the background jobs of the jobs table. Without --once it keeps "
        "running until it is stopped (Ctrl+C or a termination signal). A job cut "
        "short by Ctrl+C is queued again before the command exits."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--once",
            action="store_true",
            help="Run the jobs that are due now, then exit.",
        )
        parser.add_argument(
            "--recover",
            action="store_true",
            help=(
                "First queue again the jobs left running by a stopped worker. "
                "Use it only when no other worker is running on this database."
            ),
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if options["recover"]:
            self.stdout.write(f"Jobs queued again: {worker.recover()}")
        if options["once"]:
            self.stdout.write(f"Jobs run: {worker.run_due()}")
            return
        stop = threading.Event()
        try:
            with stop_on_sigterm(stop):
                worker.run_until(stop, worker.POLL_INTERVAL_SECONDS)
        except KeyboardInterrupt:
            pass  # run_one has already queued the interrupted job again
        self.stdout.write("Stopped.")

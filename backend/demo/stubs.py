# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""DEMO-STUB helper (x05 b2).

A computation not yet built is a function decorated with ``demo_stub``, whose
first argument is a literal ``<change-id>#<task-id>`` string. A comment marker
with the same id may sit on the line above. ``tools/demo/stubs.py`` lists every
such id and checks the task exists in an OpenSpec tasks.md.
"""

import functools
import re
from collections.abc import Callable
from typing import ParamSpec

from django.conf import settings

P = ParamSpec("P")
TASK_ID = re.compile(r"[a-z0-9][a-z0-9-]*#[A-Za-z0-9][A-Za-z0-9._-]*")


def demo_stub[R](
    task_id: str, result: R
) -> Callable[[Callable[P, object]], Callable[P, R]]:
    """Return ``result`` in demo mode, raise ``NotImplementedError`` otherwise.

    ``task_id`` is ``<change-id>#<task-id>``, e.g. ``x05-product-walkthrough#a4``.
    The demo-mode setting is read at call time.
    """

    if not TASK_ID.fullmatch(task_id):
        raise ValueError(f"demo_stub id must be <change-id>#<task-id>, got {task_id!r}")

    def decorate(func: Callable[P, object]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            if not settings.BIOHACKIT_DEMO_MODE:
                raise NotImplementedError(
                    f"{func.__qualname__} is a demo stub for {task_id}; "
                    "it is not implemented and only works in demo mode"
                )
            return result

        return wrapper

    return decorate

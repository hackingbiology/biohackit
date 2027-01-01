# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Seed-file models that belong to another app (M05 b2 part 2).

An app registers its models when it is loaded (`AppConfig.ready`), as in `jobs.registry`:
so `seed_reference` reads them and `terminology` imports nothing from that app."""

from collections.abc import Callable, Collection
from dataclasses import dataclass
from typing import Any

from terminology.models import Source


@dataclass(frozen=True)
class SeedHandler:
    """`parse` reads the fields of a row without a database: it gives what `store` takes,
    or a `str` that names the field and says what is wrong. Fields that it accepts have a
    `quote`, which the loader looks for in the stored catalog.

    `store` gets that, the source, and the file and row for its errors. It runs in the
    transaction of the file and is True when it created a row."""

    parse: Callable[[Any], Any]
    store: Callable[[Any, Source, str], bool]
    # The catalog slugs whose substance has a rule in use; None for what is not a rule.
    slugs_with_rule: Callable[[], Collection[str]] | None = None


_handlers: dict[str, SeedHandler] = {}


def register(model: str, handler: SeedHandler) -> None:
    """Make `handler` read the rows of `model`; a model has one handler."""
    if _handlers.get(model, handler) != handler:
        raise ValueError(f"The seed model '{model}' already has another handler.")
    _handlers[model] = handler


def handler_for(model: Any) -> SeedHandler | None:
    return _handlers.get(model) if isinstance(model, str) else None


def models() -> list[str]:
    return sorted(_handlers)


def slugs_with_rule() -> set[str]:
    """Of every registered model together."""
    readers = (handler.slugs_with_rule for handler in _handlers.values())
    return {slug for read in readers if read is not None for slug in read()}

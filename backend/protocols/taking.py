# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""What one person takes on a day, from all their protocols (MVP1 1.3 part 1).

Design: openspec/changes/mvp1-first-release/design-taking.md. Read-only. The version in
effect on the day decides: drafts and completed protocols are left out, paused ones are
listed apart and never counted. The answer holds codes, no sentence.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Any, cast

from django.contrib.auth.models import AbstractBaseUser

from substances.models import Product, Substance

from .daily_schedule import _dose
from .ingredient_totals import label_products, label_totals
from .models import Protocol, State
from .timeline import Versions, entry_day, start_of, started_day, version_on

NOT_STARTED = "not_started"
AS_NEEDED = "as_needed"
NO_PRODUCT = "no_product"
NO_UNITS = "no_units_per_day"
NO_INGREDIENTS = "no_ingredients"
NO_LABEL_AMOUNT = "no_label_amount"
NOT_COUNTED = (
    NOT_STARTED,
    AS_NEEDED,
    NO_PRODUCT,
    NO_UNITS,
    NO_INGREDIENTS,
    NO_LABEL_AMOUNT,
)


@dataclass(frozen=True)
class Taken:
    """One intervention of the version in effect, by its position in that version."""

    protocol: Protocol
    state: str
    position: int
    item: dict[str, Any]
    since: date

    @property
    def ref(self) -> dict[str, int]:
        return {"protocol": self.protocol.pk, "position": self.position}


def _first_day(
    versions: Versions, since: date | None, item: dict[str, Any], day: date
) -> date:
    """The day on which `item`, of the version in effect on `day`, was first in use. When it
    never was (a future first day, or nothing but a pause so far), the day it is planned
    from: the one the owner gave, not before the item entered the protocol (Q4205)."""
    given = start_of(item)
    if given is not None and given > day:
        return given
    started = started_day(versions, since, item, day)
    if started is not None:
        return started
    # Never None: the version in effect on `day` holds the item.
    entered = cast(date, entry_day(versions, since, item, day))
    return entered if given is None else max(entered, given)


def _taken_on(owner: AbstractBaseUser, day: date) -> list[Taken]:
    """Two queries, whatever the number of protocols and versions."""
    found = []
    protocols = Protocol.objects.filter(owner_id=owner.pk).prefetch_related("versions")
    for protocol in protocols:
        versions = list(protocol.versions.all())
        since = protocol.in_effect_since
        version = version_on(versions, since, day)
        if version is None:
            continue
        for position, item in enumerate(version.snapshot["interventions"]):
            first = _first_day(versions, since, item, day)
            state = version.snapshot["state"]
            found.append(Taken(protocol, state, position, item, first))
    return found


def _substances(items: Iterable[dict[str, Any]]) -> dict[int, Substance]:
    ids = {i["substance_id"] for i in items if "substance_id" in i}
    found = Substance.objects.filter(pk__in=ids).prefetch_related("catalog_entries")
    return {s.pk: s for s in found}


def _ref(row: Product | None) -> dict[str, Any] | None:
    return None if row is None else {"id": row.pk, "name": row.name}


def _substance_data(substance: Substance | None) -> dict[str, Any] | None:
    if substance is None:
        return None
    return {
        "id": substance.pk,
        "name": substance.name,
        "catalog_entries": [
            {"slug": e.slug, "name": e.name, "state": e.state}
            for e in substance.catalog_entries.all()
            # An entry without a version has no page to open.
            if e.current_version_id is not None
        ],
    }


def _item_data(
    taken: Taken, products: dict[int, Product], substances: dict[int, Substance]
) -> dict[str, Any]:
    item = taken.item
    return {
        **taken.ref,
        "protocol_title": taken.protocol.title,
        "name": item["name"],
        "dose": _dose(item),
        "schedule": item.get("schedule", ""),
        "cadence": item.get("cadence"),
        "as_needed": "as_needed" in item,
        "product": _ref(products.get(item.get("product_id", 0))),
        "substance": _substance_data(substances.get(item.get("substance_id", 0))),
        "since": taken.since.isoformat(),
    }


def _reason(taken: Taken, product: Product | None, day: date) -> str | None:
    """Why the whole item adds nothing to the totals: the first reason that holds."""
    item = taken.item
    if taken.since > day:
        return NOT_STARTED
    if "as_needed" in item:
        return AS_NEEDED
    if product is None:
        return NO_PRODUCT
    if "units_per_day" not in item:
        return NO_UNITS
    return None if product.ingredients.all() else NO_INGREDIENTS


def _totals(
    in_use: list[Taken], products: dict[int, Product], day: date
) -> dict[str, Any]:
    """The totals of the items in use, and what they leave out."""
    counted = []
    left_out: list[dict[str, Any]] = []
    for taken in in_use:
        product = products.get(taken.item.get("product_id", 0))
        reason = _reason(taken, product, day)
        if reason is None:
            counted.append((taken.ref, taken.item))
            continue
        row = {**taken.ref, "name": taken.item["name"], "product": _ref(product)}
        left_out.append({**row, "substance": None, "reason": reason})
    substances = label_totals(products, counted)["substances"]
    names = {(t.protocol.pk, t.position): t.item["name"] for t in in_use}
    left_out += [
        {
            "protocol": row["protocol"],
            "position": row["position"],
            "name": names[row["protocol"], row["position"]],
            "product": {"id": row["product"], "name": row["product_name"]},
            "substance": {"id": found["substance"], "name": found["name"]},
            "reason": NO_LABEL_AMOUNT,
        }
        for found in substances
        for row in found["without_amount"]
    ]
    left_out.sort(key=lambda row: (row["protocol"], row["position"]))
    return {
        "totals": [
            {
                "substance": found["substance"],
                "name": found["name"],
                "amounts": found["totals"],
            }
            for found in substances
            if found["totals"]
        ],
        "not_counted": left_out,
    }


def taking(owner: AbstractBaseUser, day: date) -> dict[str, Any]:
    """What `owner` takes on `day`, what is paused, and the total a day of the labels."""
    found = _taken_on(owner, day)
    in_use = [taken for taken in found if taken.state == State.ACTIVE]
    paused = [taken for taken in found if taken.state == State.PAUSED]
    items = [taken.item for taken in (*in_use, *paused)]
    products = label_products(owner, items)
    substances = _substances(items)
    return {
        "date": day.isoformat(),
        "in_use": [_item_data(taken, products, substances) for taken in in_use],
        "paused": [_item_data(taken, products, substances) for taken in paused],
        **_totals(in_use, products, day),
    }

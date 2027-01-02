# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Fixed rules on one line of a draft: what is missing, and which catalog item it names.

No AI and no network call. A rule gives a warning code; it never fills or changes a
value, except that a value nobody could read is emptied.
"""

from dataclasses import dataclass
from typing import Any

from django.db.models import Q

from core.models import Biomarker
from substances.models import Substance, normalise_name
from substances.services import SubstanceError
from substances.synonyms import resolve_name
from terminology.models import BiomarkerSynonym, Unit

from .models import LineKind, Origin
from .parsing import Values

# Kind -> the field its origin speaks of.
VALUE_FIELD = {
    LineKind.INTAKE: "amount",
    LineKind.INGREDIENT: "amount",
    LineKind.LAB_RESULT: "value",
}
UNIT_OF = {"amount": "unit", "value": "unit"}
PROFILE_UNITS = {"height": "height_unit", "weight": "weight_unit"}


@dataclass(frozen=True)
class CheckedLine:
    values: Values
    substance: Substance | None
    biomarker: Biomarker | None
    warnings: list[dict[str, str]]


def _blank(value: Any) -> bool:
    return not str(value).strip()


def _warning(code: str, field: str) -> dict[str, str]:
    return {"code": code, "field": field}


def _substance(name: str) -> Substance | None:
    try:
        return resolve_name(name, queue=False).substance
    except SubstanceError:  # longer than any stored name once case-folded
        return None


def _biomarker(name: str) -> Biomarker | None:
    """The one indicator that holds this reviewed name (the rule of E01 for markers)."""
    holders = Biomarker.objects.filter(
        pk__in=BiomarkerSynonym.objects.filter(
            normalised_name=normalise_name(name), reviewed_at__isnull=False
        ).values("biomarker_id")
    )[:2]
    return holders[0] if len(holders) == 1 else None


def _unit_warnings(
    values: Values, units: dict[str, str], known_only: bool
) -> list[dict[str, str]]:
    """`units`: field of a value -> field of its unit."""
    found = []
    for value_field, unit_field in units.items():
        unit = str(values[unit_field]).strip()
        if _blank(values[value_field]):
            continue
        if not unit:
            found.append(_warning("unit_missing", unit_field))
        elif (
            known_only
            and not Unit.objects.filter(Q(ucum_code=unit) | Q(display=unit)).exists()
        ):
            found.append(_warning("unit_unknown", unit_field))
    return found


def _value_warnings(kind: str, values: Values, origin: str) -> list[dict[str, str]]:
    field = VALUE_FIELD[LineKind(kind)]
    if origin == Origin.UNREADABLE:
        return [_warning("value_unreadable", field)]
    if _blank(values[field]):
        return [_warning("value_missing", field)]
    return _unit_warnings(
        values, {field: UNIT_OF[field]}, known_only=kind != LineKind.INTAKE
    )


def _name_warnings(name: str, matched: bool) -> list[dict[str, str]]:
    if _blank(name):
        return [_warning("name_missing", "name")]
    return [] if matched else [_warning("name_not_matched", "name")]


def _intake_warnings(
    values: Values, origin: str, has_children: bool
) -> list[dict[str, str]]:
    """A product that is stopped or changed needs neither a dose nor its ingredients."""
    found = _value_warnings(LineKind.INTAKE, values, origin)
    if values["action"] != "add":
        return [w for w in found if w["code"] != "value_missing"]
    if not has_children:
        found.append(_warning("ingredients_missing", "ingredients"))
    return found


def check_line(
    kind: str,
    values: Values,
    origin: str,
    has_children: bool,
    chosen: Biomarker | None = None,
) -> CheckedLine:
    """The line as it is kept: values, catalog item and warnings. `chosen`: the
    indicator that the person gave to a lab result, instead of the one of its name."""
    if origin == Origin.UNREADABLE:
        values = {**values, VALUE_FIELD[LineKind(kind)]: ""}
    substance = biomarker = None
    if kind == LineKind.PROFILE:
        warnings = _unit_warnings(values, PROFILE_UNITS, known_only=True)
    elif kind == LineKind.LAB_REPORT:
        dated = not _blank(values["sample_date"])
        warnings = [] if dated else [_warning("date_missing", "sample_date")]
    elif kind == LineKind.INTAKE:
        warnings = _intake_warnings(values, origin, has_children)
    else:
        name = values["name"]
        if not _blank(name):
            substance = _substance(name) if kind == LineKind.INGREDIENT else None
            biomarker = _biomarker(name) if kind == LineKind.LAB_RESULT else None
        biomarker = chosen or biomarker
        matched = substance is not None or biomarker is not None
        warnings = _name_warnings(name, matched) + _value_warnings(kind, values, origin)
    return CheckedLine(values, substance, biomarker, warnings)

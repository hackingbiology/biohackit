# SPDX-License-Identifier: AGPL-3.0-or-later
"""Load the demo personas file into demo users and their lab series (x05 a4b1).

Values are written exactly as the file holds them (decimal strings, no floats). A
series whose LOINC code has no `Biomarker`, or whose unit has no terminology `Unit`,
is skipped and counted; nothing is created to fill the gap. Therapies follow in a4b2.
"""

import importlib.util
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any

from allauth.account.models import EmailAddress
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction

from accounts.models import Profile, User
from core.models import Biomarker, LabReport, LabReportOrigin, LabResult
from terminology.models import Unit

from .models import DemoProvenance

DEMO_EMAIL_DOMAIN = "demo.invalid"  # reserved TLD: never routable
SKIP_NO_BIOMARKER = "no-biomarker"
SKIP_NO_UNIT = "no-unit"
SKIP_NEEDS_LAB = "needs-laboratory-and-method"

Persona = Mapping[str, Any]


class LoadError(Exception):
    """The file or the database cannot be loaded; the message names the problem."""


@dataclass
class LoadSummary:
    users: int = 0
    reports: int = 0
    results: int = 0
    skipped: Counter[str] = field(default_factory=Counter)


def dataset_problems(path: Path) -> list[str]:
    """Run tools/demo/check_dataset.py on one file (the same rules as CI)."""
    script = Path(settings.BASE_DIR).parent / "tools" / "demo" / "check_dataset.py"
    spec = importlib.util.spec_from_file_location("check_dataset", script)
    if spec is None or spec.loader is None:
        raise LoadError(f"cannot load {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    removals = module.load_removals(Path(settings.BASE_DIR) / "demo" / "removals.txt")
    return list(dict.fromkeys(module.check_file(path, removals)))


def read_personas(path: Path) -> list[Persona]:
    if not path.is_file():
        raise LoadError(f"file not found: {path}")
    if path.name != "personas.json":
        raise LoadError(f"{path} must be named personas.json")
    problems = dataset_problems(path)
    if problems:
        raise LoadError(f"{path} fails the dataset check: " + "; ".join(problems))
    top = json.loads(
        path.read_text(encoding="utf-8"), parse_float=_no_number, parse_int=_no_number
    )
    personas = list(top["personas"])
    for persona in personas:
        _validate_persona(persona)
    ids = [str(p["id"]) for p in personas]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise LoadError("persona ids must be unique; repeated: " + ", ".join(repeated))
    return personas


def _no_number(text: str) -> Decimal:
    raise LoadError(f"a JSON number ({text}) was found; values must be decimal strings")


def _need(node: Mapping[str, Any], keys: Sequence[str], what: str) -> None:
    for key in keys:
        if not isinstance(node.get(key), str) or not node[key]:
            raise LoadError(f"{what} lacks a text value for '{key}'")


def _validate_persona(persona: Persona) -> None:
    _need(persona, ["id"], "a persona")
    for lab in persona.get("labs", []):
        what = f"{persona['id']} lab"
        _need(lab, ["loinc_code", "ucum"], what)
        for point in lab["points"]:
            _need(point, ["date", "value"], f"{what} {lab['loinc_code']} point")
            _validate_provenance(point["provenance"], f"{what} {lab['loinc_code']}")
            try:
                date.fromisoformat(point["date"])
            except ValueError as exc:
                raise LoadError(
                    f"{what} {lab['loinc_code']}: bad date {point['date']}"
                ) from exc


def _validate_provenance(block: Mapping[str, Any], what: str) -> None:
    kind = block.get("kind")
    if kind == "sampled":
        _need(block, ["note"], f"{what} provenance")
    elif kind == "post":
        _need(
            block,
            ["pseudonym", "site", "post_url", "post_date", "snapshot_hash"],
            f"{what} provenance",
        )
        try:
            URLValidator(schemes=["http", "https"])(block["post_url"])
        except ValidationError as exc:
            raise LoadError(f"{what}: post_url is not an http(s) URL") from exc
        try:
            date.fromisoformat(block["post_date"])
        except ValueError as exc:
            raise LoadError(f"{what}: bad post_date {block['post_date']}") from exc
    else:
        raise LoadError(f"{what} provenance kind must be post or sampled, not {kind!r}")


def refuse_real_database() -> None:
    if User.objects.filter(is_demo=False).exists():
        raise LoadError(
            "the database holds a user that is not a demo user; "
            "load_demo only runs on a demo-only database"
        )


def _persona_user(persona: Persona, password: str) -> User:
    handle = str(persona["id"])
    email = f"{handle}@{DEMO_EMAIL_DOMAIN}"
    user = User.objects.filter(email=email).first()
    if user is None:
        user = User.objects.create_user(
            email=email, password=password, is_demo=True, username=handle
        )
    else:
        user.set_password(password)
        user.username = handle
        user.save()
    Profile.objects.update_or_create(user=user, defaults={"display_name": handle[:50]})
    EmailAddress.objects.update_or_create(
        user=user, email=email, defaults={"verified": True, "primary": True}
    )
    return user


def _provenance(result: LabResult, block: Mapping[str, Any]) -> DemoProvenance:
    if block["kind"] == "sampled":
        return DemoProvenance(result=result, kind="sampled", note=block["note"])
    return DemoProvenance(
        result=result,
        kind="post",
        pseudonym=str(block["pseudonym"]),
        site=str(block["site"]),
        post_url=str(block["post_url"]),
        post_date=date.fromisoformat(str(block["post_date"])),
        snapshot_hash=str(block["snapshot_hash"]),
    )


def _series_skip(
    lab: Mapping[str, Any], biomarkers: Mapping[str, Biomarker], units: set[str]
) -> str | None:
    biomarker = biomarkers.get(str(lab["loinc_code"]))
    if biomarker is None:
        return SKIP_NO_BIOMARKER
    if str(lab["ucum"]) not in units:
        return SKIP_NO_UNIT
    if biomarker.requires_provenance_before_storing:
        return SKIP_NEEDS_LAB  # the file holds no laboratory or method
    return None


def _decimal(text: str, lab: Mapping[str, Any]) -> Decimal:
    try:
        return Decimal(text)
    except ArithmeticError as exc:
        raise LoadError(f"{lab['loinc_code']}: '{text}' is not a decimal") from exc


def _load_labs(
    user: User, labs: Sequence[Mapping[str, Any]], summary: LoadSummary
) -> None:
    biomarkers = {b.loinc_code: b for b in Biomarker.objects.select_related("unit")}
    units = set(Unit.objects.values_list("ucum_code", flat=True))
    by_date: dict[str, list[tuple[Mapping[str, Any], Mapping[str, Any]]]] = {}
    for lab in labs:
        reason = _series_skip(lab, biomarkers, units)
        if reason:
            summary.skipped[reason] += 1
            continue
        for point in lab["points"]:
            by_date.setdefault(str(point["date"]), []).append((lab, point))
    for day in sorted(by_date):
        report = LabReport.objects.create(owner=user, origin=LabReportOrigin.MANUAL)
        summary.reports += 1
        moment = datetime.combine(date.fromisoformat(day), time.min, tzinfo=UTC)
        for lab, point in by_date[day]:
            try:
                result = LabResult.objects.create(
                    report=report,
                    biomarker=biomarkers[str(lab["loinc_code"])],
                    collected_at=moment,
                    reported_value=_decimal(str(point["value"]), lab),
                    reported_unit=str(lab["ucum"]),
                )
            except ValidationError as exc:
                raise LoadError(
                    f"{user.username} {lab['loinc_code']} value {point['value']} "
                    f"cannot be stored: {'; '.join(exc.messages)}"
                ) from exc
            _provenance(result, point["provenance"]).save()
            summary.results += 1


@transaction.atomic
def load_personas(path: Path) -> LoadSummary:
    """Create or update the demo users and replace their lab reports, all or nothing."""
    personas = read_personas(path)
    refuse_real_database()
    summary = LoadSummary()
    password = settings.BIOHACKIT_DEMO_PASSWORD
    if not password:
        return summary
    for persona in personas:
        user = _persona_user(persona, password)
        summary.users += 1
        LabReport.objects.filter(owner=user).delete()
        _load_labs(user, persona.get("labs", []), summary)
    return summary

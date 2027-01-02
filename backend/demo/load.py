# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Load the demo personas file into demo users, their lab series (x05 a4b1) and their
therapies (a4b2).

Values are written exactly as the file holds them (decimal strings, no floats). A
series whose LOINC code has no `Biomarker`, or whose unit has no terminology `Unit`,
is skipped and counted; nothing is created to fill the gap. Only for a file marked
synthetic (x05 b3c) are the missing `Unit` and `Biomarker` rows of its codes created,
without ranges, categories or conversions. A persona's therapies
become one draft `Protocol`, built through `protocols.services`; a therapy whose
substance, unit or timing is not known is skipped and counted the same way. The products,
the running protocol and the intakes of a synthetic persona are loaded by `routine`, its
nutrition, exercise and therapy sessions by `habits`, and the draft it can try, from the
file `drafts.json` beside this one, by `drafts`.
"""

import importlib.util
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any

from allauth.account.models import EmailAddress
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from rest_framework.exceptions import (  # type: ignore[import-untyped]  # DRF ships no stubs
    ValidationError as ServiceValidationError,
)

from accounts.models import Profile, User
from catalog.linking import linked_substances
from core.models import Biomarker, BiomarkerRole, LabReport, LabReportOrigin, LabResult
from protocols import services as protocol_services
from protocols.models import Protocol
from substances.models import Substance, SubstanceCode, normalise_name
from substances.services import create_substance
from terminology.models import Source, Unit

from .drafts import DRAFTS_FILE, clear_drafts, load_draft, read_drafts
from .extract import _substance_names
from .habits import clear_habits, load_habits
from .load_common import (
    LoadError,
    LoadSummary,
    Persona,
    Registry,
    provenance_row,
    timing_wording,
)
from .models import intervention_hash
from .routine import clear_routine, load_routine

DEMO_EMAIL_DOMAIN = "demo.invalid"  # reserved TLD: never routable
SKIP_NO_BIOMARKER = "no-biomarker"
SKIP_NO_UNIT = "no-unit"
SKIP_NEEDS_LAB = "needs-laboratory-and-method"
SKIP_NO_SUBSTANCE = "no-substance"
SKIP_AMBIGUOUS_SUBSTANCE = "ambiguous-substance"
SKIP_NO_TIMING = "no-timing"
SYNTHETIC_SOURCE = "Synthetic demo data"
SYNTHETIC_SOURCE_URL = (
    "https://github.com/hackingbiology/biohackit/blob/main/docs/DEMO-DATA.md"
)
SYNTHETIC_KEYS = {"kind", "note"}
Therapy = Mapping[str, Any]


@dataclass(frozen=True)
class Dataset:
    """The personas, and the analyte names by LOINC code of a synthetic file (None for
    a file of post or sampled values)."""

    personas: list[Persona]
    synthetic_analytes: Mapping[str, str] | None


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


def read_dataset(path: Path) -> Dataset:
    if not path.is_file():
        raise LoadError(f"file not found: {path}")
    if path.name != "personas.json":
        raise LoadError(f"{path} must be named personas.json")
    problems = dataset_problems(path)
    if problems:
        raise LoadError(f"{path} fails the dataset check: " + "; ".join(problems))
    # Integers are exact and the file needs them (seed, corpus counts, FHIR Timing).
    # A lab value or a dose must still be text, which `_need` checks.
    top = json.loads(
        path.read_text(encoding="utf-8"),
        parse_float=_no_number,
        parse_constant=_no_number,
    )
    personas = list(top["personas"])
    for persona in personas:
        _validate_persona(persona)
    ids = [str(p["id"]) for p in personas]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise LoadError("persona ids must be unique; repeated: " + ", ".join(repeated))
    return Dataset(personas, top["analytes"] if "synthetic" in top else None)


def _drafts_beside(path: Path, personas: Sequence[Persona]) -> dict[str, Any]:
    """The draft blocks in the file beside the personas, by persona; without it, none."""
    drafts_path = path.with_name(DRAFTS_FILE)
    if not drafts_path.is_file():
        return {}
    problems = dataset_problems(drafts_path)
    if problems:
        raise LoadError(
            f"{drafts_path} fails the dataset check: " + "; ".join(problems)
        )
    return read_drafts(drafts_path, {str(persona["id"]) for persona in personas})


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
    therapies = persona.get("therapies", [])
    if therapies:
        _need(persona, ["title"], f"persona {persona['id']}")
    for therapy in therapies:
        _validate_therapy(therapy, f"{persona['id']} therapy")


def _validate_therapy(therapy: Therapy, what: str) -> None:
    _need(therapy, ["substance_name", "ucum", "dose", "date"], what)
    what = f"{what} {therapy['substance_name']}"
    _validate_provenance(therapy["provenance"], what)
    try:
        date.fromisoformat(therapy["date"])
    except ValueError as exc:
        raise LoadError(f"{what}: bad date {therapy['date']}") from exc
    codes = therapy.get("substance_codes")
    if not isinstance(codes, list) or not all(isinstance(c, Mapping) for c in codes):
        raise LoadError(f"{what}: substance_codes must be a list of objects")
    for code in codes:
        _need(code, ["system", "code"], f"{what} substance code")
    if not isinstance(therapy.get("timing"), Mapping):
        raise LoadError(f"{what}: timing must be an object")


def _validate_provenance(block: Mapping[str, Any], what: str) -> None:
    kind = block.get("kind")
    if kind == "sampled":
        _need(block, ["note"], f"{what} provenance")
    elif kind == "synthetic":
        _need(block, ["note"], f"{what} provenance")
        if set(block) != SYNTHETIC_KEYS:
            raise LoadError(f"{what}: a synthetic value names no post or source")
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
        raise LoadError(
            f"{what} provenance kind must be post, sampled or synthetic, not {kind!r}"
        )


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
    # `about` is only in a synthetic file; the dataset check has read its values.
    given = {k: v for k, v in persona.get("about", {}).items() if k != "provenance"}
    Profile.objects.update_or_create(
        user=user, defaults={"display_name": handle[:50], **given}
    )
    EmailAddress.objects.update_or_create(
        user=user, email=email, defaults={"verified": True, "primary": True}
    )
    return user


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
            provenance_row(point["provenance"], result=result).save()
            summary.results += 1


def load_registry() -> Registry:
    by_code: dict[tuple[str, str], set[int]] = {}
    rows = SubstanceCode.objects.values_list("system", "code", "substance_id")
    for system, code, substance_id in rows:
        by_code.setdefault((system, code), set()).add(substance_id)
    return Registry(
        ids_by_code={k: frozenset(v) for k, v in by_code.items()},
        # Registry names and resolvable synonyms, resolved as the extractor does.
        ids_by_name={k: frozenset(v) for k, v in _substance_names().items()},
        names=dict(Substance.objects.values_list("id", "name")),
        units=frozenset(Unit.objects.values_list("ucum_code", flat=True)),
        ids_by_entry=linked_substances(),
    )


def _substance_ids(therapy: Therapy, registry: Registry) -> frozenset[int]:
    """Substances named by the file's codes; only when no code matches, by its name."""
    coded: set[int] = set()
    for code in therapy["substance_codes"]:
        coded |= registry.ids_by_code.get((code["system"], code["code"]), frozenset())
    if coded:
        return frozenset(coded)
    name = normalise_name(therapy["substance_name"])
    return registry.ids_by_name.get(name, frozenset())


def _intervention(therapy: Therapy, registry: Registry) -> dict[str, str] | str:
    """The protocol intervention of one therapy, or the reason it is skipped."""
    ids = _substance_ids(therapy, registry)
    if not ids:
        return SKIP_NO_SUBSTANCE
    if len(ids) > 1:
        return SKIP_AMBIGUOUS_SUBSTANCE
    if therapy["ucum"] not in registry.units:
        return SKIP_NO_UNIT
    wording = timing_wording(therapy["timing"])
    if wording is None:
        return SKIP_NO_TIMING
    return {
        "name": registry.names[next(iter(ids))],
        "amount": therapy["dose"],
        "unit": therapy["ucum"],
        "schedule": wording,
    }


def _create_protocol(
    user: User, persona: Persona, kept: Sequence[tuple[Therapy, dict[str, str]]]
) -> Protocol:
    """One draft protocol through the same service, and so the same checks, as the API."""
    try:
        protocol, _ = protocol_services.create(
            user,
            {
                "title": persona["title"],
                "in_effect_since": min(therapy["date"] for therapy, _ in kept),
                "interventions": [item for _, item in kept],
            },
        )
    except ServiceValidationError as exc:
        raise LoadError(
            f"{persona['id']} therapies cannot be stored: {exc.detail}"
        ) from exc
    for (therapy, _), stored in zip(kept, protocol.interventions, strict=True):
        if stored["amount"] != therapy["dose"]:
            raise LoadError(
                f"{persona['id']} {therapy['substance_name']}: dose "
                f"'{therapy['dose']}' would not be stored exactly"
            )
    return protocol


def _load_therapies(
    user: User, persona: Persona, registry: Registry, summary: LoadSummary
) -> None:
    kept: list[tuple[Therapy, dict[str, str]]] = []
    for therapy in persona.get("therapies", []):
        item = _intervention(therapy, registry)
        if isinstance(item, str):
            summary.therapies_skipped[item] += 1
        else:
            kept.append((therapy, item))
    if not kept:
        return
    protocol = _create_protocol(user, persona, kept)
    summary.protocols += 1
    for index, (therapy, _) in enumerate(kept):
        provenance_row(
            therapy["provenance"],
            protocol=protocol,
            intervention_index=index,
            # What the row vouches for: an edited intervention no longer matches.
            intervention_hash=intervention_hash(protocol.interventions[index]),
        ).save()
        summary.therapies += 1


def _create_synthetic_catalogue(
    personas: Sequence[Persona], names: Mapping[str, str], summary: LoadSummary
) -> None:
    """The missing Unit, Biomarker and Substance rows a synthetic file uses. Existing rows
    are left as they are."""
    source, _ = Source.objects.get_or_create(
        name=SYNTHETIC_SOURCE,
        version="",
        defaults={
            "licence": "AGPL-3.0-or-later",
            "url": SYNTHETIC_SOURCE_URL,
            "retrieved_at": datetime.now(tz=UTC).date(),
        },
    )
    unit_by_analyte = {
        lab["loinc_code"]: lab["ucum"] for p in personas for lab in p.get("labs", [])
    }
    ingredients = [
        ingredient
        for persona in personas
        for product in persona.get("products", [])
        for ingredient in product["ingredients"]
    ]
    therapies = [t for p in personas for t in p.get("therapies", [])]
    dose_units = {item["ucum"] for item in [*therapies, *ingredients]}
    for code in sorted({*unit_by_analyte.values(), *dose_units}):
        _, created = Unit.objects.get_or_create(
            ucum_code=code, defaults={"display": code, "source": source}
        )
        summary.units_created += created
    for loinc_code, ucum in sorted(unit_by_analyte.items()):
        _, created = Biomarker.objects.get_or_create(
            loinc_code=loinc_code,
            defaults={
                "name": names[loinc_code],
                "role": BiomarkerRole.BASELINE,
                "unit": Unit.objects.get(ucum_code=ucum),
                "source": source,
            },
        )
        summary.biomarkers_created += created
    _create_missing_substances(
        sorted({str(i["substance_name"]) for i in ingredients}), summary
    )


def _create_missing_substances(names: Sequence[str], summary: LoadSummary) -> None:
    """A substance row with only its name: no code and no class is invented for it."""
    registry = load_registry()
    for name in {normalise_name(name): name for name in names}.values():
        if registry.substance_named(name) is None:
            create_substance({"name": name})
            summary.substances_created += 1


@transaction.atomic
def load_personas(path: Path) -> LoadSummary:
    """Create or update the demo users and replace their lab reports, protocols, products,
    intakes, nutrition, exercise and therapy sessions and drafts, all or nothing."""
    dataset = read_dataset(path)
    drafts = _drafts_beside(path, dataset.personas)
    refuse_real_database()
    summary = LoadSummary()
    password = settings.BIOHACKIT_DEMO_PASSWORD
    if not password:
        return summary
    if dataset.synthetic_analytes is not None:
        _create_synthetic_catalogue(
            dataset.personas, dataset.synthetic_analytes, summary
        )
    registry = load_registry()
    for persona in dataset.personas:
        user = _persona_user(persona, password)
        summary.users += 1
        LabReport.objects.filter(owner=user).delete()
        _load_labs(user, persona.get("labs", []), summary)
        clear_routine(user)
        _load_therapies(user, persona, registry, summary)
        load_routine(user, persona, registry, summary)
        clear_habits(user)
        load_habits(user, persona, summary)
        clear_drafts(user)
        load_draft(user, drafts.get(str(persona["id"])), summary)
    return summary

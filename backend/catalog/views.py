# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Public, read-only API of the evidence catalog (E01, design 5).

No session or token is read, except for the staff list `code-review/`. Each answer that holds text of a source names the source,
its licence and the address of the original.
"""

from typing import Any

from django.db.models import Case, Count, IntegerField, Q, QuerySet, Value, When
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError  # type: ignore[import-untyped]  # DRF ships no stubs
from rest_framework.permissions import (  # type: ignore[import-untyped]
    AllowAny,
    IsAdminUser,
    IsAuthenticated,
)
from rest_framework.request import Request  # type: ignore[import-untyped]
from rest_framework.response import Response  # type: ignore[import-untyped]
from rest_framework.settings import api_settings  # type: ignore[import-untyped]
from rest_framework.throttling import ScopedRateThrottle  # type: ignore[import-untyped]
from rest_framework.views import APIView  # type: ignore[import-untyped]

from substances.models import CodeSystem, SubstanceCode, normalise_name

from .linking import no_single_compound
from .models import (
    CatalogSource,
    Category,
    Citation,
    CompoundOutcome,
    CompoundResult,
    Entry,
    EntryState,
    EntryVersion,
    Finding,
    Kind,
    Level,
    MarkerRow,
    Release,
    Side,
    Study,
)

PAGE_SIZE = 50
# Strongest evidence first: the order of the source's levels, not a score.
LEVEL_ORDER = Case(
    *(When(level=level, then=Value(i)) for i, level in enumerate(Level.values)),
    output_field=IntegerField(),
)


def source_data(source: CatalogSource) -> dict[str, str]:
    return {
        "name": source.name,
        "publisher": source.publisher,
        "licence": source.licence,
        "licence_url": source.licence_url,
        "url": source.home_url,
    }


def category_data(category: Category) -> dict[str, Any]:
    section = category.parent or category
    return {"key": section.key, "name": section.name}


def entry_line(entry: Entry) -> dict[str, Any]:
    version = entry.current_version
    assert version is not None  # listed entries always have a version
    return {
        "slug": entry.slug,
        "name": entry.name,
        "kind": entry.kind,
        "state": entry.state,
        "category": category_data(entry.category),
        "conclusion": version.conclusion,
        "finding_counts": version.finding_counts,
        "reviewed_on": version.reviewed_on,
        "url": version.url,
    }


def entry_ref(entry: Entry) -> dict[str, str]:
    return {"slug": entry.slug, "name": entry.name, "state": entry.state}


def codes_data(entry: Entry) -> list[dict[str, Any]]:
    """The codes the linked substance holds today, also when an old version is shown."""
    if entry.substance is None:
        return []
    return [
        {
            "system": c.system,
            "code": c.code,
            "source": c.source,
            "fetched_on": c.fetched_on,
            "provisional": c.provisional,
        }
        for c in entry.substance.codes.all()
    ]


def biomarker_data(row: MarkerRow) -> dict[str, str] | None:
    """Null: the marker stays as the source wrote it."""
    if row.biomarker is None:
        return None
    return {"loinc_code": row.biomarker.loinc_code, "name": row.biomarker.name}


def word_start(field: str, query: str) -> Q:
    """Each word of the query starts a word of the field: "vit d" finds "vitamin d3"."""
    match = Q()
    for word in normalise_name(query).split():
        match &= Q(**{f"{field}__startswith": word}) | Q(
            **{f"{field}__contains": f" {word}"}
        )
    return match


def choice(request: Request, key: str, allowed: list[str]) -> str:
    value: str = request.query_params.get(key, "")
    if value and value not in allowed:
        raise ValidationError({key: f"must be one of: {', '.join(allowed)}"})
    return value


class CatalogView(APIView):  # type: ignore[misc]  # base is Any: DRF untyped
    authentication_classes: list[Any] = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "catalog"

    def page(self, rows: QuerySet[Any]) -> tuple[list[Any], dict[str, Any]]:
        raw = self.request.query_params.get("page", "1")
        if not (raw.isascii() and raw.isdigit() and 0 < int(raw[:9]) <= 100_000):
            raise ValidationError({"page": "must be a whole number from 1"})
        number = int(raw)
        count = rows.count()
        start = (number - 1) * PAGE_SIZE
        return list(rows[start : start + PAGE_SIZE]), {
            "count": count,
            "page": number,
            "pages": max(1, -(-count // PAGE_SIZE)),
        }

    def sources(self) -> list[dict[str, str]]:
        return [source_data(s) for s in CatalogSource.objects.order_by("id")]


def listed() -> QuerySet[Entry]:
    return (
        Entry.objects.filter(current_version__isnull=False)
        .select_related("source", "category__parent", "current_version")
        .order_by("name", "id")
    )


class OverviewView(CatalogView):
    def get(self, request: Request) -> Response:
        live = Q(entries__state=EntryState.LIVE)
        totals: dict[int, dict[str, Any]] = {}
        for category in Category.objects.select_related("parent").annotate(
            live=Count("entries", filter=live)
        ):
            section = category.parent or category
            row = totals.setdefault(
                section.pk,
                {
                    "key": section.key,
                    "name": section.name,
                    "description": section.description,
                    "count": 0,
                },
            )
            row["count"] += category.live
        release = Release.objects.order_by("-id").first()
        latest = listed().order_by("-current_version__modified_on", "name")[:10]
        return Response(
            {
                "sources": self.sources(),
                "entries": Entry.objects.filter(state=EntryState.LIVE).count(),
                "loaded_at": release.fetched_at if release else None,
                "categories": sorted(totals.values(), key=lambda c: c["name"]),
                "latest": [
                    {**entry_ref(e), "modified_on": e.current_version.modified_on}
                    for e in latest
                    if e.current_version
                ],
            }
        )


class EntryListView(CatalogView):
    def get(self, request: Request) -> Response:
        rows = listed()
        if query := request.query_params.get("q", "").strip():
            named = Entry.objects.filter(word_start("names__normalised_name", query))
            rows = rows.filter(pk__in=named.values("pk"))
        if category := request.query_params.get("category", ""):
            rows = rows.filter(
                Q(category__key=category) | Q(category__parent__key=category)
            )
        if kind := choice(request, "kind", list(Kind.values)):
            rows = rows.filter(kind=kind)
        entries, meta = self.page(rows)
        return Response(
            {
                "sources": self.sources(),
                **meta,
                "results": [entry_line(e) for e in entries],
            }
        )


class EntryView(CatalogView):
    def get(self, request: Request, slug: str, number: int | None = None) -> Response:
        entry = get_object_or_404(listed(), slug=slug)
        version = entry.current_version
        if number is not None:
            version = get_object_or_404(entry.versions, number=number)
        assert version is not None
        return Response(
            {
                "source": source_data(entry.source),
                **entry_line(entry),
                "conclusion": version.conclusion,
                "finding_counts": version.finding_counts,
                "url": version.url,
                "title": version.title,
                "doi": version.doi,
                "published_on": version.published_on,
                "modified_on": version.modified_on,
                "reviewed_on": version.reviewed_on,
                "version": version.number,
                "is_current": version.pk == entry.current_version_id,
                "structure_ok": version.structure_ok,
                "substance": entry.substance_id,
                "codes": codes_data(entry),
                "no_single_compound": no_single_compound(entry),
                "other_names": [
                    {"name": n.name, "ambiguous": n.ambiguous}
                    for n in entry.names.all()
                    if not n.is_main
                ],
                "findings": [
                    {
                        "side": f.side,
                        "level": f.level,
                        "title": f.title,
                        "text": f.text,
                        "conflicted": f.conflicted,
                        "not_central_to": f.not_central_to,
                    }
                    for f in version.findings.all()
                ],
                "markers": [
                    {
                        "marker": m.marker,
                        "range": m.range_text,
                        "why": m.why,
                        "notes": m.notes,
                        "biomarker": biomarker_data(m),
                    }
                    for m in version.marker_rows.select_related("biomarker")
                ],
                "sections": [
                    {"key": s.key, "title": s.title, "text": s.text}
                    for s in version.sections.all()
                ],
                "citations": [
                    {
                        "study": c.study_id,
                        "label": c.label,
                        "url": c.study.url,
                        "pmid": c.study.pmid,
                    }
                    for c in version.citations.select_related("study")
                ],
            }
        )


class VersionListView(CatalogView):
    def get(self, request: Request, slug: str) -> Response:
        entry = get_object_or_404(listed(), slug=slug)
        return Response(
            {
                "source": source_data(entry.source),
                **entry_ref(entry),
                "versions": [
                    {
                        "version": v.number,
                        "modified_on": v.modified_on,
                        "reviewed_on": v.reviewed_on,
                        "loaded_at": v.release.fetched_at,
                        "is_current": v.pk == entry.current_version_id,
                    }
                    for v in entry.versions.select_related("release")
                ],
            }
        )


def current(prefix: str) -> Q:
    """Rows of the version each live entry shows now."""
    return Q(
        **{
            f"{prefix}__in": EntryVersion.objects.filter(
                pk__in=Entry.objects.filter(state=EntryState.LIVE).values(
                    "current_version"
                )
            )
        }
    )


class FindingListView(CatalogView):
    """Which interventions report an effect, and at which level."""

    def get(self, request: Request) -> Response:
        rows = Finding.objects.filter(current("version")).select_related(
            "version__entry"
        )
        if query := request.query_params.get("q", "").strip():
            rows = rows.filter(word_start("normalised_title", query))
        if side := choice(request, "side", list(Side.values)):
            rows = rows.filter(side=side)
        if level := choice(request, "level", list(Level.values)):
            rows = rows.filter(level=level)
        found, meta = self.page(rows.order_by(LEVEL_ORDER, "normalised_title", "id"))
        return Response(
            {
                "sources": self.sources(),
                **meta,
                "results": [
                    {
                        "entry": entry_ref(f.version.entry),
                        "side": f.side,
                        "level": f.level,
                        "title": f.title,
                        "conflicted": f.conflicted,
                        "not_central_to": f.not_central_to,
                    }
                    for f in found
                ],
            }
        )


class MarkerListView(CatalogView):
    """Which interventions name a marker, and why. These rows are not safety rules."""

    def get(self, request: Request) -> Response:
        rows = MarkerRow.objects.filter(current("version")).select_related(
            "version__entry", "biomarker"
        )
        if query := request.query_params.get("q", "").strip():
            rows = rows.filter(word_start("normalised_marker", query))
        found, meta = self.page(rows.order_by("normalised_marker", "id"))
        return Response(
            {
                "sources": self.sources(),
                **meta,
                "results": [
                    {
                        "entry": entry_ref(m.version.entry),
                        "marker": m.marker,
                        "range": m.range_text,
                        "why": m.why,
                        "biomarker": biomarker_data(m),
                    }
                    for m in found
                ],
            }
        )


class StudyView(CatalogView):
    def get(self, request: Request, pk: int) -> Response:
        cited = (
            Citation.objects.filter(current("version"))
            .select_related("version__entry")
            .order_by("version__entry__name", "id")
        )
        study = get_object_or_404(Study, pk=pk)
        return Response(
            {
                "sources": self.sources(),
                "id": study.pk,
                "url": study.url,
                "pmid": study.pmid,
                "entries": [
                    {"entry": entry_ref(c.version.entry), "label": c.label}
                    for c in cited.filter(study=study)
                ],
            }
        )


class CodeReviewView(CatalogView):
    """Staff only: entries whose names did not agree on one compound, and entries whose
    compound another substance holds too. Nothing is merged or chosen here."""

    authentication_classes = api_settings.DEFAULT_AUTHENTICATION_CLASSES
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        held = SubstanceCode.objects.filter(system=CodeSystem.PUBCHEM_CID)
        repeated = (
            held.order_by()
            .values("code")
            .annotate(holders=Count("substance"))
            .filter(holders__gt=1)
            .values("code")
        )
        shared = held.filter(code__in=repeated).values("substance")
        rows = (
            CompoundResult.objects.filter(entry__substance__isnull=False)
            .filter(
                Q(outcome=CompoundOutcome.AGREED, entry__substance__in=shared)
                | ~Q(outcome__in=[CompoundOutcome.AGREED, CompoundOutcome.NO_COMPOUND])
            )
            .select_related("entry")
        )
        found, meta = self.page(rows)
        holders: dict[str, list[dict[str, Any]]] = {}
        codes = held.filter(code__in=[str(r.cid) for r in found if r.cid is not None])
        for code in codes.select_related("substance"):
            holders.setdefault(code.code, []).append(
                {"id": code.substance_id, "name": code.substance.name}
            )
        return Response(
            {
                **meta,
                "results": [
                    {
                        "entry": entry_ref(r.entry),
                        "substance": r.entry.substance_id,
                        "outcome": r.outcome,
                        "cid": r.cid,
                        "found": r.found,
                        "checked_on": r.checked_on,
                        "same_compound": [
                            h
                            for h in holders.get(str(r.cid), [])
                            if h["id"] != r.entry.substance_id
                        ],
                    }
                    for r in found
                ],
            }
        )

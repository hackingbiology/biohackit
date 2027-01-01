# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Guard: a backend module reads a reviewed table only with `in_use()` or
`awaiting_resolution()` (MVP1 design 3).

It reads the source code, so it sees what is written, not what is computed: a model
that reaches a query through a variable is refused where it is put in that variable.
Models that later extend ReviewedModel are covered without a change here."""

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest
from django.apps import apps

from terminology.models import ReviewedModel

BACKEND = Path(__file__).resolve().parents[1]
EXEMPT = {
    "terminology/seed_loader.py",
    "planning/seed_rules.py",  # a loader too: it looks for the row that is stored
    "terminology/admin.py",
    "planning/admin.py",
}
SKIPPED_DIRS = {"tests", "migrations", ".venv"}
QUERIES = {"in_use", "awaiting_resolution"}
MANAGERS = {"objects", "_default_manager", "_base_manager"}
HARMLESS_CALLS = {"isinstance", "issubclass"}

REVIEWED = [m for m in apps.get_models() if issubclass(m, ReviewedModel)]
MODEL_NAMES = {m.__name__ for m in REVIEWED}
RELATIONS = [
    f.remote_field
    for m in REVIEWED
    for f in m._meta.get_fields()
    if f.many_to_one and not f.remote_field.hidden
]
REVERSE_SETS = {r.get_accessor_name() for r in RELATIONS}
LOOKUPS = {r.field.related_query_name() for r in RELATIONS} | REVERSE_SETS
STRINGS = {m._meta.label.casefold() for m in REVIEWED} | {
    n.casefold() for n in MODEL_NAMES
}


def _imported_names(tree: ast.AST) -> dict[str, str]:
    """Local name -> reviewed model, for every import, also with `as`."""
    return {
        alias.asname or alias.name: alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
        if alias.name in MODEL_NAMES
    }


def _is_lookup(text: str) -> bool:
    return text.split("__")[0].lstrip("-") in LOOKUPS


def _defines_a_relation(parent: ast.AST | None) -> bool:
    return isinstance(parent, ast.keyword) and parent.arg == "related_name"


def _followed_by_a_query(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> bool:
    parent = parents.get(node)
    return isinstance(parent, ast.Attribute) and parent.attr in QUERIES


def _model_misused(node: ast.expr, parents: dict[ast.AST, ast.AST]) -> bool:
    parent = parents[node]
    if isinstance(parent, ast.Attribute):
        return parent.attr in MANAGERS and not _followed_by_a_query(parent, parents)
    if isinstance(parent, ast.Call) and node is not parent.func:
        called = parent.func
        return not (isinstance(called, ast.Name) and called.id in HARMLESS_CALLS)
    if isinstance(parent, ast.Assign | ast.NamedExpr | ast.For | ast.comprehension):
        return not isinstance(parents.get(parent), ast.ClassDef)  # Meta.model = ...
    return isinstance(parent, ast.List | ast.Tuple | ast.Set | ast.Dict | ast.keyword)


def direct_reads(code: str) -> list[int]:
    """Lines that reach a reviewed table without one of the two queries."""
    tree = ast.parse(code)
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    names = _imported_names(tree) | {n: n for n in MODEL_NAMES}
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in names:
            bad = _model_misused(node, parents)
        elif isinstance(node, ast.Attribute) and node.attr in MODEL_NAMES:
            bad = _model_misused(node, parents)
        elif isinstance(node, ast.Attribute) and node.attr in REVERSE_SETS:
            bad = not _followed_by_a_query(node, parents)
        elif isinstance(node, ast.keyword) and node.arg is not None:
            bad = _is_lookup(node.arg)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            bad = not _defines_a_relation(parents.get(node)) and (
                _is_lookup(node.value) or node.value.casefold() in STRINGS
            )
        else:
            continue
        if bad:
            lines.add(getattr(node, "lineno", 0))
    return sorted(lines)


def _modules() -> Iterator[tuple[str, Path]]:
    for path in sorted(BACKEND.rglob("*.py")):
        relative = path.relative_to(BACKEND)
        if not SKIPPED_DIRS & set(relative.parts):
            yield relative.as_posix(), path


def test_every_read_goes_through_one_of_the_two_queries() -> None:
    modules = dict(_modules())
    assert EXEMPT | {"core/views.py", "terminology/selectors.py"} <= set(modules)
    found = {
        name: lines
        for name, path in modules.items()
        if name not in EXEMPT
        and (lines := direct_reads(path.read_text(encoding="utf-8")))
    }
    assert found == {}


IMPORT = "from terminology.models import ReferenceRange\n"
RULE = "from planning.models import SafetyRule\n"


@pytest.mark.parametrize(
    "planted",
    [
        IMPORT + "ReferenceRange.objects.filter(pk=1)",
        IMPORT + "ReferenceRange._default_manager.all()",
        "from terminology.models import ReferenceRange as R\nR.objects.all()",
        "from terminology import models\nmodels.SafetyThreshold.objects.first()",
        IMPORT + "get_object_or_404(ReferenceRange, pk=1)",
        IMPORT + "Table = ReferenceRange\nTable.objects.all()",
        IMPORT + "for t in (ReferenceRange,):\n    t.objects.all()",
        IMPORT + "rows = ReferenceRange.objects",
        "biomarker.referencerange_set.all()",
        "biomarker.optimalrange_set.exclude(unit_id=1)",
        "biomarker.unitconversion_set.first()",
        "unit.conversions_from.all()",
        "getattr(biomarker, 'safetythreshold_set').all()",
        "Biomarker.objects.filter(referencerange__low__gt=1)",
        "Biomarker.objects.values('safetythreshold__high')",
        "Biomarker.objects.prefetch_related('referencerange_set')",
        "apps.get_model('terminology', 'ReferenceRange').objects.all()",
        "apps.get_model('terminology.UnitConversion')",
        RULE + "SafetyRule.objects.filter(pk=1)",
        "from planning import models\nmodels.PreparationRequirement.objects.first()",
        "substance.safetyrule_set.all()",
        "biomarker.preparationrequirement_set.all()",
        "Substance.objects.filter(safetyrule__interval_days__gt=1)",
        "apps.get_model('planning', 'SafetyRule')",
        "apps.get_model('planning.SafetyRule')",
        "apps.get_model('planning.PreparationRequirement')",
    ],
)
def test_the_guard_fails_on_a_planted_read(planted: str) -> None:
    assert direct_reads(planted)


@pytest.mark.parametrize(
    "allowed",
    [
        IMPORT + "ReferenceRange.objects.in_use().filter(pk=1)",
        IMPORT + "ReferenceRange.objects.awaiting_resolution()",
        RULE + "SafetyRule.objects.in_use().filter(pk=1)",
        RULE + "SafetyRule.objects.awaiting_resolution()",
        "biomarker.referencerange_set.in_use().exclude(unit_id=1)",
        IMPORT + "def f(row: ReferenceRange) -> ReferenceRange | None: ...",
        IMPORT + "class S:\n    class Meta:\n        model = ReferenceRange",
        IMPORT + "isinstance(row, ReferenceRange)",
    ],
)
def test_the_guard_accepts_the_two_queries(allowed: str) -> None:
    assert direct_reads(allowed) == []

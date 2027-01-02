# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The stored rows a plan is computed from (M05 b3 part 2). Every name, code, interval and
source is invented. Days are counted from DAY. The builders are used by the tests of the
route too."""

from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from accounts.models import Profile, User
from core.models import (
    Biomarker,
    BiomarkerRole,
    LabReport,
    LabResult,
    LabResultGetbasedProvenance,
)
from planning.inputs import (
    Analyte,
    AppliesTo,
    ContestedRule,
    Person,
    Result,
    Substance,
)
from planning.models import (
    PlannerSetting,
    PreparationRequirement,
    RuleArea,
    SafetyRule,
)
from planning.selectors import requirements, stored_inputs
from planning.services import plan_for
from protocols.models import Protocol, ProtocolVersion
from substances.models import Product, ProductIngredient
from substances.models import Substance as SubstanceRow
from terminology.models import Source, Unit
from tests.reviewed import CONTESTED, RESOLVED, REVIEW

DAY = date(2026, 3, 2)
NOON = datetime(2026, 3, 2, 12, tzinfo=UTC)

pytestmark = pytest.mark.django_db


def on(offset: int) -> date:
    return DAY + timedelta(days=offset)


def at(offset: int) -> datetime:
    return NOON + timedelta(days=offset)


def person(name: str = "one", **profile: Any) -> User:
    user = User.objects.create_user(
        email=f"{name}@example.com", password="invented-pass-9"
    )
    Profile.objects.update_or_create(
        user=user, defaults={"display_name": name, **profile}
    )
    return user


def source() -> Source:
    return Source.objects.get_or_create(
        name="INVENTED SOURCE",
        defaults={
            "licence": "test only",
            "url": "https://example.org/invented",
            "retrieved_at": date(2026, 1, 1),
        },
    )[0]


def marker(letter: str = "A") -> Biomarker:
    unit, _ = Unit.objects.get_or_create(
        ucum_code="xa/L", defaults={"display": "xa/L", "source": source()}
    )
    return Biomarker.objects.get_or_create(
        loinc_code=f"0000-{letter}",
        defaults={
            "name": f"Marker {letter}",
            "role": BiomarkerRole.SAFETY,
            "unit": unit,
            "source": source(),
        },
    )[0]


def substance(letter: str = "A") -> SubstanceRow:
    return SubstanceRow.objects.get_or_create(name=f"Substance {letter}")[0]


def take(row: SubstanceRow, phase: str | None = "maintenance") -> dict[str, Any]:
    declared = {} if phase is None else {"phase": phase}
    return {"name": row.name, "substance_id": row.pk, **declared}


def measure(letter: str, purpose: str, **keys: Any) -> dict[str, Any]:
    return {"loinc_code": f"0000-{letter}", "purpose": purpose, **keys}


def add_version(
    protocol: Protocol, offset: int, state: str, *items: dict[str, Any]
) -> ProtocolVersion:
    """`items` are interventions and measures together."""
    return ProtocolVersion.objects.create(
        protocol=protocol,
        number=protocol.versions.count() + 1,
        snapshot={
            "title": protocol.title,
            "state": state,
            "interventions": [i for i in items if "name" in i],
            "measures": [i for i in items if "purpose" in i],
        },
        created_at=at(offset),
        actor=protocol.owner,
        reason="Invented reason",
    )


def protocol(
    owner: User,
    *items: dict[str, Any],
    offset: int = -200,
    state: str = "active",
    title: str = "Protocol P",
) -> Protocol:
    row = Protocol.objects.create(owner=owner, title=title, tracked_since=on(-500))
    add_version(row, offset, state, *items)
    return row


def rule(about: SubstanceRow | None, analyte: Biomarker, **over: Any) -> SafetyRule:
    """A rule in use since long before DAY, unless `over` says otherwise."""
    given: dict[str, Any] = {
        **REVIEW,
        "active_since": on(-500),
        "first_active_on": on(-500),
        "reason": "INVENTED REASON",
        "area": "us",
        **over,
    }
    return SafetyRule.objects.create(
        substance=about, biomarker=analyte, source=source(), **given
    )


def waiting_rule(
    about: SubstanceRow | None, analyte: Biomarker, **over: Any
) -> SafetyRule:
    unused = {"active_since": None, "first_active_on": None}
    return rule(about, analyte, **{**CONTESTED, **unused, **over})


def preparation(analyte: Biomarker, **over: Any) -> PreparationRequirement:
    given: dict[str, Any] = {
        **REVIEW,
        "active_since": on(-500),
        "kind": "fasting",
        "text": "INVENTED PREPARATION",
        **over,
    }
    return PreparationRequirement.objects.create(
        biomarker=analyte, source=source(), **given
    )


def result(
    owner: User, analyte: Biomarker, offset: int | None, **over: Any
) -> LabResult:
    report = LabReport.objects.create(owner=owner, origin="manual")
    given: dict[str, Any] = {
        "validation_state": "user_confirmed",
        "collected_at": None if offset is None else at(offset),
        "reported_value": Decimal("987.654"),
        "reported_unit": "xa/L",
        **over,
    }
    return LabResult.objects.create(report=report, biomarker=analyte, **given)


def from_getbased(row: LabResult, flag: str, entry: int) -> None:
    LabResultGetbasedProvenance.objects.create(
        result=row,
        has_marker_sources=False,
        manually_edited=False,
        imported_with_present=False,
        flag=flag,
        entry_date=on(entry),
    )


# --- protocols and what they name ------------------------------------------------------- #


def test_every_protocol_and_version_of_the_owner_is_read_and_no_other():
    owner, other = person(), person("two")
    protocol(other, title="Protocol X")
    running = protocol(owner, offset=-20, title="Protocol P")
    add_version(running, -10, "paused")
    add_version(running, 1, "active")  # after the stated day
    ended = protocol(owner, state="completed", title="Protocol Q")
    draft = Protocol.objects.create(
        owner=owner, title="Protocol R", tracked_since=on(-500)
    )

    stored = stored_inputs(owner, DAY)

    assert stored.titles == {
        running.pk: "Protocol P",
        ended.pk: "Protocol Q",
        draft.pk: "Protocol R",
    }
    numbers = {h.id: [v.number for v in h.versions] for h in stored.due.histories}
    assert numbers == {running.pk: [1, 2, 3], ended.pk: [1], draft.pk: []}
    seen = [(p.id, p.version, p.state) for p in stored.plan.protocols]
    assert seen == [(running.pk, 2, "paused"), (ended.pk, 1, "completed")]


def test_the_two_dates_of_a_protocol_reach_the_engine():
    owner = person()
    row = protocol(owner)
    Protocol.objects.filter(pk=row.pk).update(
        in_effect_since=on(-300), tracked_since=on(-250)
    )
    [history] = stored_inputs(owner, DAY).due.histories
    assert (history.in_effect_since, history.tracked_since) == (on(-300), on(-250))


def test_linked_substances_ingredients_and_declared_markers_are_named():
    owner, other = person(), person("two")
    sub_a, sub_b, sub_c = substance("A"), substance("B"), substance("C")

    def product(whose: User, *parts: SubstanceRow) -> Product:
        made = Product.objects.create(
            owner=whose,
            name="Product P",
            label_source="INVENTED LABEL",
            label_fetched_on=DAY,
        )
        for part in parts:
            ProductIngredient.objects.create(
                product=made, substance=part, label_source="INVENTED LABEL"
            )
        return made

    own, foreign = product(owner, sub_b, sub_c), product(other, sub_c)
    marker("A"), marker("B")
    protocol(
        owner,
        take(sub_a),
        {"name": "Product P", "product_id": own.pk},
        {"name": "Product X", "product_id": foreign.pk},
        {"name": "Something"},
        measure("A", "efficacy", interval_days=30, optional=True),
        measure("Z", "safety"),
    )

    plan = stored_inputs(owner, DAY).plan

    [found] = plan.protocols
    names = [
        (i.chosen and i.chosen.name, sorted(s.name for s in i.ingredients), i.phase)
        for i in found.interventions
    ]
    assert names == [
        ("Substance A", [], "maintenance"),
        (None, ["Substance B", "Substance C"], None),
        (None, [], None),  # a product of another person
        (None, [], None),
    ]
    assert [(m.loinc_code, m.interval_days, m.optional) for m in found.measures] == [
        ("0000-A", 30, True),
        ("0000-Z", None, False),
    ]
    assert plan.analytes == (Analyte("0000-A", "Marker A"),)


# --- the person ------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("profile", "day", "expected"),
    [
        ({"date_of_birth": date(1990, 3, 2), "sex": "F"}, on(0), Person(36, "F")),
        ({"date_of_birth": date(1990, 3, 2), "sex": "F"}, on(-1), Person(35, "F")),
        ({"sex": "X"}, on(0), Person(None, "X")),
        ({"sex": "N"}, on(0), Person(None, None)),
        ({}, on(0), Person(None, None)),
    ],
)
def test_age_is_the_one_of_the_stated_day_and_no_answer_is_not_known(
    profile: dict[str, Any], day: date, expected: Person
):
    assert stored_inputs(person(**profile), day).plan.person == expected


def test_the_window_is_zero_until_the_person_chooses():
    owner = person()
    PlannerSetting.objects.create(owner=person("two"), window_days=9)
    assert stored_inputs(owner, DAY).due.window_days == 0
    PlannerSetting.objects.create(owner=owner, window_days=14)
    assert stored_inputs(owner, DAY).due.window_days == 14


# --- rules and preparations ------------------------------------------------------------- #


def test_only_a_rule_in_use_is_read_with_its_source_and_its_review():
    sub_a, mark_a, mark_b = substance(), marker(), marker("B")
    used = rule(
        sub_a,
        mark_a,
        interval_days_start=10,
        interval_days=40,
        age_min_years=8,
        age_max_years=9,
        sex="F",
        area="cn",
        first_active_on=on(-600),
    )
    resolved = rule(None, mark_b, area="none", **RESOLVED)
    rule(sub_a, mark_b, active_since=None)  # confirmed, not in use
    rule(sub_a, mark_b, **{**RESOLVED, "active_since": None})  # dropped by a person

    plan = stored_inputs(person(), DAY).plan

    first, second = plan.rules
    assert (first.id, second.id) == (used.pk, resolved.pk)
    assert first.substance == Substance(sub_a.pk, "Substance A")
    assert first.analyte == Analyte("0000-A", "Marker A")
    assert (first.interval_days_start, first.interval_days) == (10, 40)
    assert first.applies_to == AppliesTo(8, 9, "F")
    assert (first.area, second.area) == ("cn", "none")
    assert (first.active_since, first.first_active_on) == (on(-500), on(-600))
    assert (first.quote, first.reason) == (REVIEW["quote"], "INVENTED REASON")
    assert (first.origin, first.origin_tool) == ("ai", "TEST TOOL A")
    assert first.source.url == "https://example.org/invented"
    assert first.source.retrieved_on == date(2026, 1, 1)
    assert (first.review.tool, first.review.resolved_by) == ("TEST TOOL B", None)
    assert second.substance is None
    assert second.review.resolved_by == "Test Person"
    assert plan.contested == ()


def test_a_contested_rule_gives_only_its_identity_and_its_review():
    """Its substance and its marker are named also when nobody takes or declares them."""
    sub_a = substance()
    waiting_rule(sub_a, marker(), interval_days=77, age_min_years=8, sex="F")
    waiting_rule(None, marker("B"), interval_days=78, area="eu")

    plan = stored_inputs(person(), DAY).plan

    doubt = CONTESTED["review_text"]
    chosen = Substance(sub_a.pk, "Substance A")
    assert plan.rules == ()
    assert set(plan.contested) == {
        ContestedRule(
            chosen,
            Analyte("0000-A", "Marker A"),
            "us",
            doubt,
            AppliesTo(8, None, "F"),
        ),
        ContestedRule(None, Analyte("0000-B", "Marker B"), "eu", doubt),
    }


def test_the_preparations_in_use_come_in_the_order_of_their_kinds():
    mark_a, mark_b, sub_a, sub_b = marker(), marker("B"), substance(), substance("B")
    preparation(mark_a, kind="washout", substance=sub_b)
    preparation(mark_a, kind="washout", substance=sub_a)
    window = {"window_start": time(7), "window_end": time(9, 30)}
    preparation(mark_a, kind="time_window", **window)
    preparation(mark_a)
    preparation(mark_a, kind="instruction", active_since=None)
    preparation(mark_a, kind="not_fasting", **{**CONTESTED, "active_since": None})
    preparation(mark_b)

    found = requirements(["0000-A", "0000-C"])

    assert list(found) == ["0000-A"]
    assert [(r.kind, r.substance and r.substance.name) for r in found["0000-A"]] == [
        ("fasting", None),
        ("time_window", None),
        ("washout", "Substance A"),
        ("washout", "Substance B"),
    ]


# --- results ---------------------------------------------------------------------------- #


def test_results_keep_their_three_dates_and_their_import_flag():
    owner, mark = person(), marker()
    late = datetime(2026, 3, 1, 23, 30, tzinfo=UTC)
    typed = result(owner, mark, None, collected_at=late, reported_at=at(1))
    imported = result(owner, mark, None, validation_state="entered")
    from_getbased(imported, "ai_read", -9)
    withdrawn = result(owner, mark, -3, validation_state="retracted")
    result(person("two"), mark, -1)

    assert stored_inputs(owner, DAY).due.results == (
        Result("0000-A", typed.report_id, "user_confirmed", on(-1), None, on(1)),
        Result("0000-A", imported.report_id, "entered", None, on(-9), None, "ai_read"),
        Result("0000-A", withdrawn.report_id, "retracted", on(-3)),
    )


def test_the_value_of_a_result_is_never_read():
    owner = person()
    result(owner, marker(), -3)
    protocol(owner, measure("A", "safety", interval_days=30))
    with CaptureQueriesContext(connection) as queries:
        plan_for(owner, DAY)
    asked = " ".join(query["sql"] for query in queries)
    assert "validation_state" in asked
    assert "reported_value" not in asked and "normalised_value" not in asked


# --- the number of queries -------------------------------------------------------------- #


def _fill(owner: User, letters: str, *areas: str) -> None:
    """For each letter a protocol, two versions, a product, two rules of each area, a
    preparation, a marker and two results."""
    for letter in letters:
        taken, mark = substance(letter), marker(letter)
        product = Product.objects.create(
            owner=owner,
            name=f"Product {letter}",
            label_source="INVENTED LABEL",
            label_fetched_on=DAY,
        )
        ProductIngredient.objects.create(
            product=product, substance=taken, label_source="INVENTED LABEL"
        )
        items = (
            take(taken),
            {"name": product.name, "product_id": product.pk},
            measure(letter, "efficacy", interval_days=30),
        )
        row = protocol(owner, *items)
        add_version(row, -100, "paused", *items)
        add_version(row, -50, "active", *items)
        for area in areas:
            rule(taken, mark, interval_days=20, area=area)
            waiting_rule(taken, mark, sex="F", area=area)
        preparation(mark)
        result(owner, mark, -40)
        from_getbased(result(owner, mark, None), "ai_read", -60)


def test_the_number_of_queries_does_not_grow():
    one, ten = person(), person("two")
    _fill(one, "A", "us")
    with CaptureQueriesContext(connection) as few:
        assert len(plan_for(one, DAY).due.items) == 1
    _fill(ten, "BCDEFGHIJK", *RuleArea.values)
    with CaptureQueriesContext(connection) as many:
        found = plan_for(ten, DAY).due.items
    assert len(found) == 10
    areas = {r.reason.rule.area for r in found[0].reasons if r.reason.rule}
    assert areas == set(RuleArea.values)
    assert len(few) == len(many)

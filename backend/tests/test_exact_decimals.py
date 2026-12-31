# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""No decimal is stored rounded on the default database (Q843)."""

from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import connection

from accounts.models import User
from core.models import (
    Biomarker,
    BiomarkerRole,
    LabReport,
    LabReportOrigin,
    LabResult,
)
from substances.models import Product, ProductIngredient, Substance
from substances.products import add_ingredient
from substances.services import SubstanceError
from terminology.models import ReferenceRange, Source, Unit, UnitConversion
from tests.reviewed import in_use

sqlite_only = pytest.mark.skipif(
    connection.vendor != "sqlite", reason="PostgreSQL keeps the full column width"
)
WIDE = "1234567890123.456"  # 16 significant digits, fits every column here


@pytest.fixture
def source(db):
    return Source.objects.create(
        name="synthetic",
        version="t1",
        licence="test only",
        url="https://example.org/synthetic",
        retrieved_at=date(2026, 12, 1),
    )


@pytest.fixture
def units(source):
    return {
        code: Unit.objects.create(ucum_code=code, display=code, source=source)
        for code in ("xa/L", "xb/L")
    }


@pytest.fixture
def analyte(source, units):
    return Biomarker.objects.create(
        name="synthetic 0000-0",
        loinc_code="0000-0",
        role=BiomarkerRole.BASELINE,
        unit=units["xa/L"],
        source=source,
    )


@sqlite_only
def test_ingredient_amount_refused_not_rounded(db):
    # scenario: self-contained-runtime::decimals-are-never-stored-rounded
    owner = User.objects.create_user(email="p@example.com", password="correct-horse-9")
    product = Product.objects.create(
        owner=owner, name="p", label_source="label", label_fetched_on=date(2026, 12, 1)
    )
    substance = Substance.objects.create(name="synthetic substance")
    data = {
        "substance": substance.pk,
        "amount_per_unit": WIDE,
        "unit": "mg",
        "label_source": "label",
    }
    with pytest.raises(SubstanceError) as caught:
        add_ingredient(product, data)
    assert "amount_per_unit" in caught.value.args[0]
    assert ProductIngredient.objects.count() == 0


@sqlite_only
def test_conversion_factor_refused_not_rounded(units, source):
    # scenario: self-contained-runtime::decimals-are-never-stored-rounded
    with pytest.raises(ValidationError) as caught:
        in_use(
            UnitConversion,
            from_unit=units["xa/L"],
            to_unit=units["xb/L"],
            factor=Decimal(WIDE),
            source=source,
        )
    assert "factor" in caught.value.message_dict
    assert UnitConversion.objects.count() == 0


@sqlite_only
@pytest.mark.parametrize("bound", ["low", "high"])
def test_range_bound_refused_not_rounded(analyte, units, source, bound):
    # scenario: self-contained-runtime::decimals-are-never-stored-rounded
    fields = {bound: Decimal(WIDE)}
    with pytest.raises(ValidationError) as caught:
        in_use(
            ReferenceRange,
            biomarker=analyte,
            unit=units["xa/L"],
            source=source,
            **fields,
        )
    assert bound in caught.value.message_dict
    assert ReferenceRange.objects.count() == 0


@sqlite_only
def test_wide_normalised_value_is_left_empty(analyte, units, source):
    # scenario: self-contained-runtime::decimals-are-never-stored-rounded
    in_use(
        UnitConversion,
        from_unit=units["xb/L"],
        to_unit=units["xa/L"],
        factor=Decimal("1.000000000001"),
        source=source,
    )
    owner = User.objects.create_user(email="n@example.com", password="correct-horse-9")
    report = LabReport.objects.create(owner=owner, origin=LabReportOrigin.MANUAL)
    result = LabResult.objects.create(
        report=report,
        biomarker=analyte,
        reported_value="12345678901234.1",
        reported_unit="xb/L",
    )
    assert result.normalised_value is None
    assert result.reported_value == Decimal("12345678901234.1")

# [M02] The OMOP export writes value_as_number as a float and can lose digits
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`GET /api/labs/reports/<id>/omop/` returns `value_as_number` as a JSON floating-point number. `LabReportOmopView` (`backend/core/views.py:352`) returns the `Decimal` of `lab_result_to_omop_measurement`, and the JSON encoder of Django REST framework turns a `Decimal` into a float. On PostgreSQL a result reported as `12345678901234.123456` (20 significant digits, stored exactly) comes out of the export with fewer digits; `value_source_value` in the same row stays exact. On the default SQLite database a value of more than 15 significant digits is refused when it is stored (Q843), so no digit is lost there.

The FHIR export of the same report writes exact numbers (`render_fhir_json`, `backend/core/fhir.py:129`), and every other decimal of the labs API is text.

Proposed answer (Q1699 in `docs/QUESTIONS.md`, open: exact decimal text or an exact JSON number).

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M02 contract `openspec/contracts/m02/api.json` describes the field as it is today (`number` or null). `docs/omop/measurement-mapping.md` says the column is `NUMERIC` and gives the source field, not how the endpoint writes it. A requirement or scenario for the exact value is needed in the M02 spec before the code changes.

## Acceptance
- The export gives the normalised value digit for digit on PostgreSQL and SQLite.
- `openspec/contracts/m02/api.json` and `docs/omop/measurement-mapping.md` say how the value is written.
- `test_known_defect_omop_value_as_number_loses_digits_on_postgresql` in `backend/tests/test_contract_m02.py` is replaced by a contract test of the exact value.
- Q1699 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
Other endpoints that may return a `Decimal` without turning it into text (not checked here).

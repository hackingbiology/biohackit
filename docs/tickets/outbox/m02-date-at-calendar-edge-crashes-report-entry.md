# [M02] A date at the edge of the calendar crashes report entry (500) and, on PostgreSQL, leaves a report that cannot be read
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/labs/reports/` answers `500` with an HTML page when `collected_at` or `reported_at` of a result is a date and time whose UTC value falls outside the years 1 to 9999, for example `0001-01-01T00:00:00+14:00` or `9999-12-31T23:59:59-14:00`. `_time` (`backend/core/views.py:70`) accepts any ISO 8601 date and time with a UTC offset.

- On the default SQLite database the conversion to UTC fails when the result is saved and nothing is stored.
- On PostgreSQL the report and the result are stored. The database driver then cannot read the timestamp back, so the answer of the `POST` is a `500`, and from then on `GET /api/labs/reports/<id>/`, `.../fhir/` and `.../omop/` of that report answer `500` too.

Only the caller's own report is affected. Whether a report stored this way exists in a real database was not checked.

Proposed answer (default of Q1701 in `docs/QUESTIONS.md`): `400` naming the field, on both databases, and nothing stored.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M02 contract `openspec/contracts/m02/api.json` lists no `500`. A requirement or scenario for the answer is needed in the M02 spec before the code changes. No range of plausible dates is proposed here: that would need a source (Q1701).

## Acceptance
- The endpoint gives the same `400` on PostgreSQL and SQLite for such a date, the response matches the contract, and no row is stored.
- `test_known_defect_date_at_the_edge_of_the_calendar_is_a_500` in `backend/tests/test_contract_m02.py` is replaced by contract tests for these cases.
- A decision is recorded on what to do with a report already stored this way on PostgreSQL.
- Q1701 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
The import routes (`/api/labs/imports/...`) and other modules that read a date and time from a request (not checked here).

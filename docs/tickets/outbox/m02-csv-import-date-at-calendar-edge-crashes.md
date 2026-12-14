# [M02] A date at the edge of the calendar crashes the CSV import confirm (500)
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/labs/imports/csv/confirm/` answers `500` with an HTML page for a row whose `collected_at` falls outside the years 1 to 9999 once converted to UTC (observed on PostgreSQL with `0001-01-01T00:00:00+14:00`). The preview of the same file answers `200` there. This is the import route of the defect of `docs/tickets/outbox/m02-date-at-calendar-edge-crashes-report-entry.md` (Q1701). Not observed on SQLite; whether anything stays stored was not checked.

Proposed answer (default of Q1751): `400` naming the row on both databases, also in the preview.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M02 contract `openspec/contracts/m02/api.json` lists no `500`. A requirement or scenario for the answer is needed in the M02 spec before the code changes.

## Acceptance
- Preview and confirm answer `400` (or a row that is not recognised) for such a date on both databases, the response matches the contract, and nothing is stored.
- `test_known_defect_csv_confirm_with_a_date_at_the_edge_of_the_calendar_is_a_500` is replaced by contract tests.
- Q1751 is closed in `docs/QUESTIONS.md`.

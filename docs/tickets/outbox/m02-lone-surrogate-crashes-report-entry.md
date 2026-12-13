# [M02] A lone surrogate in a text crashes report entry (500)
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/labs/reports/` answers `500` with an HTML page for a signed-in user when a text of the JSON body holds a lone surrogate (written `\ud800` in the JSON). Observed for `laboratory` of the report and for `loinc_code`, `reported_unit`, `method` and `device` of a result, on the default SQLite database and on PostgreSQL. The text cannot be encoded as UTF-8 for the database and the view does not handle that. A NUL character in the same fields is already refused with `400` (`backend/core/views.py:61`, `:222`). Nothing is stored by such a request; an anonymous request gets `401` first.

Proposed answer (default of Q1700 in `docs/QUESTIONS.md`): `400` naming the field, like the answer for a NUL character.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M02 contract `openspec/contracts/m02/api.json` lists no `500`. A requirement or scenario for the answer is needed in the M02 spec before the code changes.

## Acceptance
- The endpoint answers `400` naming the field for a lone surrogate in any text field, the response matches the contract, and no row is stored.
- `test_known_defect_lone_surrogate_is_a_500_the_contract_does_not_list` in `backend/tests/test_contract_m02.py` is replaced by contract tests for these cases.
- Q1700 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
The import routes (`/api/labs/imports/...`) and other modules that store a text from a request (not checked here).

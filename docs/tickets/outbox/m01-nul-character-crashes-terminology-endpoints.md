# [M01] The two terminology endpoints crash (500) on a NUL character on PostgreSQL
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
On PostgreSQL, `GET /api/terminology/loinc/?q=a%00b` and `GET /api/terminology/biomarkers/a%00b/ranges/` answer `500` with an HTML page for a signed-in user. The NUL character reaches the database driver, which refuses it, and the views do not handle that (`backend/terminology/views.py:57`, `:82`). On the default SQLite database the same requests answer `200` with an empty page and `404`. Nothing is stored or changed by such a request; an anonymous request gets `401` first.

Proposed answer (default of Q1625 in `docs/QUESTIONS.md`): `400` with the message under `q` for the search, and `404` for the ranges, on every database.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M01 contract `openspec/contracts/m01/api.json` lists no `500`. A requirement or scenario for the answer is needed in `openspec/changes/m01-terminology-reference-data/specs/terminology-reference-data/spec.md` before the code changes.

## Acceptance
- Both endpoints give the same answer on PostgreSQL and SQLite for a NUL character, and the response matches the contract.
- `test_known_defect_nul_character_is_a_500_the_contract_does_not_list` in `backend/tests/test_contract_m01.py` is replaced by contract tests for these cases.
- Q1625 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
Other endpoints that pass request text to a query (not checked here).

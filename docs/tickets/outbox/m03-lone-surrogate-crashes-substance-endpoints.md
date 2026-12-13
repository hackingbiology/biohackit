# [M03] Six substance registry endpoints crash (500) on a lone UTF-16 surrogate in a text field
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
A JSON body whose text holds a lone UTF-16 surrogate (written as the escape `\ud800`) gets `500` with an HTML page on `POST /api/substances/`, `PATCH /api/substances/{pk}/`, `POST /api/substances/{pk}/codes/`, `PATCH /api/substances/{pk}/codes/{code_id}/`, `POST /api/substances/synonyms/` (staff) and `POST /api/substances/resolve/` (any signed-in user). Observed 2026-12-13 on SQLite and on PostgreSQL. The JSON parser accepts the escape, the text check `_text` (`backend/substances/services.py:31`) refuses only a NUL character, and the text cannot be encoded for the database. Nothing is stored; an anonymous request gets `401` first.

Proposed answer (default of Q1725 in `docs/QUESTIONS.md`): `400` with the message under the refused field, the same shape as the other refusals of these routes.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M03 contract `openspec/contracts/m03/api.json` lists no `500`. A requirement or scenario for the answer is needed in `openspec/changes/m03-interventions-protocols/specs/interventions-and-catalog/spec.md` before the code changes.

## Acceptance
- The six endpoints answer `400` for such a text on SQLite and on PostgreSQL, and the response matches the contract.
- `test_known_defect_lone_surrogate_is_a_500_the_contract_does_not_list` in `backend/tests/test_contract_m03.py` is replaced by contract tests for these cases.
- Q1725 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
The product and extraction routes of `backend/substances/urls.py` and every other endpoint that stores request text: not checked here.

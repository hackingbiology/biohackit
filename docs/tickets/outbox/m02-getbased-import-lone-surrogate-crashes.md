# [M02] A lone surrogate in a get-based marker key crashes the import preview and confirm (500)
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/labs/imports/getbased/preview/` and `.../confirm/` answer `500` with an HTML page for a signed-in user when the key of an unrecognised marker in the uploaded JSON holds a lone surrogate (written `\ud800`). The key is copied into a row of the answer (`backend/core/getbased_import.py`, `_rows`) and the answer cannot be encoded as UTF-8. Nothing is stored. An anonymous request gets `401` first.

Proposed answer (default of Q1749 in `docs/QUESTIONS.md`): `400` naming the file. Other texts copied from an archive into the answer were not checked.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M02 contract `openspec/contracts/m02/api.json` lists no `500`. A requirement or scenario for the answer is needed in the M02 spec before the code changes.

## Acceptance
- Both routes answer `400` (or a row) for a lone surrogate in any text copied into the answer, the response matches the contract, and nothing is stored.
- `test_known_defect_getbased_lone_surrogate_in_a_marker_key_is_a_500` in `backend/tests/test_contract_m02.py` is replaced by contract tests for these cases.
- Q1749 is closed in `docs/QUESTIONS.md`.

# [M02] A JSON body that is not an object crashes the CSV import preview and confirm (500)
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/labs/imports/csv/preview/` and `.../confirm/` answer `500` with an HTML page when the request body is JSON and is a list, a text, a number or `null`: `redact_terms` (`backend/core/lab_import.py:84`) calls `.get` on the body before the file is looked for. The get-based routes look for the file first and answer `400`. Nothing is stored. M00 has the same pattern (Q1601).

Proposed answer (default of Q1750): the `400` of a missing file.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M02 contract `openspec/contracts/m02/api.json` lists no `500`. A requirement or scenario for the answer is needed in the M02 spec before the code changes.

## Acceptance
- Both routes answer `400` for a JSON body that is not an object, the response matches the contract, and nothing is stored.
- The eight cases of `test_known_defect_csv_import_with_a_json_body_that_is_not_an_object_is_a_500` in `backend/tests/test_contract_m02.py` move to the contract tests.
- Q1750 is closed in `docs/QUESTIONS.md`.

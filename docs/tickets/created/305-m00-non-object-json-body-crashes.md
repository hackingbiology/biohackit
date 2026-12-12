# [M00] Three account endpoints crash (500) on a JSON body that is not an object
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`PATCH /api/me/username`, `POST /api/auth/me/erase/` and `POST /api/demo/login` answer `500` with an HTML page when the JSON request body is not an object (`[1]`, `"text"`, `1`, `null`). The views call `request.data.get(...)` without checking the type (`backend/accounts/views.py:69`, `:113`, `:186`), so an `AttributeError` is raised. `POST /api/demo/login` needs no sign-in when demo mode is on. Nothing is deleted or changed by such a request.

Proposed answer (default of Q1601 in `docs/QUESTIONS.md`): `400` with a `detail` message, as for a body that is not parseable JSON.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M00 contract `openspec/contracts/m00/api.json` lists no `500` for these endpoints. A requirement or scenario for the `400` is needed in `openspec/specs/accounts-and-profiles/spec.md` before the code changes.

## Acceptance
- The three endpoints answer `400` with `detail` for a JSON body that is not an object, and the response matches the `400` of the contract.
- `test_known_defect_non_object_body_is_a_500_the_contract_does_not_list` in `backend/tests/test_contract_m00.py` is replaced by contract tests for these cases.
- Q1601 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
Whether `415` is listed in the contracts (Q1602).

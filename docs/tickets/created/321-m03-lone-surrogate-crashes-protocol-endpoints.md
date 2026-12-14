# [M03] A lone surrogate in a JSON text crashes protocol endpoints (500)
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/protocols/`, `PATCH /api/protocols/{pk}/`, `POST /api/protocols/{pk}/publish/` and `POST /api/protocols/{pk}/unpublish/` answer `500` with an HTML page when a text holds a lone UTF-16 surrogate (the JSON escape `\ud800`): the title, an intervention name, a measure code and the reason of an edit, a publish or an unpublish. The text checks refuse only a NUL character. On PostgreSQL nothing is stored; on the default SQLite database an intervention name or a measure code is stored (the 500 comes when the response is rendered). Same defect as the substance routes (Q1725, Q1775).

Proposed answer (default of Q1800): `400` with the message under the refused field (`title`, `interventions[0].name`, `measures[0].loinc_code`, `reason`).

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, scenario `product-walkthrough::api-drifts-from-its-contract`. The M03 contract lists no `500`. A requirement for the answer is needed in the M03 spec before the code changes.

## Acceptance
- The routes answer `400` for such a text, the response matches the contract, nothing is stored.
- The cases of `test_known_defect_lone_surrogate_is_a_500_the_contract_does_not_list` in `backend/tests/test_contract_m03_protocols.py` move to the refused-body tests.
- Q1800 is closed in `docs/QUESTIONS.md`.

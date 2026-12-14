# [M03] A lone surrogate in a JSON text crashes product and extraction endpoints (500)
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/substances/products/`, `PATCH .../products/{pk}/`, `POST .../products/{pk}/ingredients/`, `PATCH .../ingredients/{ingredient_id}/` and `POST /api/substances/extractions/` answer `500` with an HTML page when a text holds a lone UTF-16 surrogate (the JSON escape `\ud800`): the text checks refuse only a NUL character. Nothing is stored. Same defect as the registry routes (Q1725).

Proposed answer (default of Q1775): `400` with the message under the refused field (`entries` for an extraction).

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, scenario `product-walkthrough::api-drifts-from-its-contract`. The M03 contract lists no `500`. A requirement for the answer is needed in the M03 spec before the code changes.

## Acceptance
- The five routes answer `400` for such a text, the response matches the contract, nothing is stored.
- The cases of `test_known_defect_lone_surrogate_on_products_and_extractions` in `backend/tests/test_contract_m03.py` move to the refused-body tests.
- Q1775 is closed in `docs/QUESTIONS.md`.

# [X05] d03 part 2: M03 products and extractions contract and contract tests
Labels: autodev, test
Milestone: X05
Parent: x05-product-walkthrough d03

## Goal
Add the eight product and extraction routes of `backend/substances/urls.py` to the M03 contract, `openspec/contracts/m03/api.json`, and test the real responses against it so that API drift fails CI.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards":
- `product-walkthrough::broken-or-unmapped-contract`
- `product-walkthrough::api-drifts-from-its-contract`

## Acceptance
- `python3 tools/contracts/check.py` exits 0.
- `backend/tests/test_contract_m03.py` calls every product and extraction route and method for each status the contract lists.
- The contract's paths equal the routes and methods of `backend/substances/urls.py`; `PENDING_LATER_PARTS` is empty.
- A copy of the contract with a removed property makes the helper name the endpoint and the property.
- No FHIR or OMOP mapping without a source in the repository; `x-mapping: none` has a question (Q1770).
- No endpoint change, no migration, no new dependency, no frontend change.

## Open points
Q1770 to Q1775 in `docs/QUESTIONS.md`.

## Not in this ticket
The protocols routes and the M04 routes (later parts of d03).

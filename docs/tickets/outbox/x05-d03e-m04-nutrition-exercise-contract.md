# [X05] d03 part 5: M04 nutrition and exercise contract and contract tests
Labels: autodev, test
Milestone: X05
Parent: x05-product-walkthrough d03

## Goal
Describe the seven nutrition and exercise routes (`backend/protocols/urls.py:15-27`) in `openspec/contracts/m04/api.json`, and test the real responses against it so that API drift fails CI. This finishes d03.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards":
- `product-walkthrough::broken-or-unmapped-contract`
- `product-walkthrough::api-drifts-from-its-contract`

## Acceptance
- `python3 tools/contracts/check.py` exits 0.
- `backend/tests/test_contract_m04_nutrition_exercise.py` calls each of the thirteen methods on the seven routes for every status the contract lists.
- The contract's paths equal the routes and methods of `urls.py` and `daily_log_urls.py`; `PENDING` is empty.
- A copy of the contract with a removed property, a wrong type or an undeclared status makes the helper name the endpoint and the property or status.
- No FHIR or OMOP mapping without a source in the repository; `x-mapping: none` has a question (Q1845 to Q1849).
- No endpoint change, no migration, no new dependency, no frontend change.

## Open points
Q1845 to Q1852 in `docs/QUESTIONS.md`.

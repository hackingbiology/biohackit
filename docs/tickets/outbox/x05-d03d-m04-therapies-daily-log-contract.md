# [X05] d03 part 4: M04 therapies and daily-log contract and contract tests
Labels: autodev, test
Milestone: X05
Parent: x05-product-walkthrough d03

## Goal
Describe the five therapy routes (`backend/protocols/urls.py:7-14`) and the four daily-log routes (`backend/protocols/daily_log_urls.py`) in a new contract, `openspec/contracts/m04/api.json`, and test the real responses against it so that API drift fails CI.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards":
- `product-walkthrough::broken-or-unmapped-contract`
- `product-walkthrough::api-drifts-from-its-contract`

## Acceptance
- `python3 tools/contracts/check.py` exits 0.
- `backend/tests/test_contract_m04.py` calls every one of the eleven methods on the nine routes for each status the contract lists.
- The contract's paths plus `PENDING` equal the routes and methods of the two URL files; `PENDING` lists only the seven nutrition and exercise routes.
- A copy of the contract with a removed property, a removed route or an undeclared status makes the helper name the endpoint and the property or status.
- No FHIR or OMOP mapping without a source in the repository; `x-mapping: none` has a question (Q1820, Q1821).
- No endpoint change, no migration, no new dependency, no frontend change.

## Open points
Q1820 to Q1824 in `docs/QUESTIONS.md`.

## Not in this ticket
The nutrition and exercise routes (part 5 of d03).

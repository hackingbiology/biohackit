# [X05] d02 part 1: M00 accounts contract and contract tests
Labels: autodev, test
Milestone: X05
Parent:

## Goal
Write the first real module contract, `openspec/contracts/m00/api.json`, for the nine routes of `backend/accounts/urls.py`, and test the real responses against it so that API drift fails CI.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards":
- `product-walkthrough::broken-or-unmapped-contract`
- `product-walkthrough::api-drifts-from-its-contract`

## Acceptance
- `python3 tools/contracts/check.py` exits 0 and reports 1 contract and 0 problems.
- `backend/tests/test_contract_m00.py` calls every route and method of `backend/accounts/urls.py` for each status the contract lists, and compares the URL patterns with the contract's paths.
- A copy of the contract with one response property removed makes the helper name the endpoint and the property.
- No `x-fhir` or `x-omop` value without a source in the repository; every `x-mapping: none` chosen for lack of a source has a question in `docs/QUESTIONS.md`.
- No endpoint change, no migration, no new dependency, no frontend change.

## Open points
Q1595 (no FHIR or OMOP mapping for accounts and profiles), Q1596 (`sex` is not marked as coded), Q1597 (allauth headless routes have no contract), Q1598 (directory name `m00`), Q1599 (limits written only as text), Q1600 (statuses not listed), Q1601 (`500` on a JSON body that is not an object, ticket `m00-non-object-json-body-crashes.md`), Q1602 (`415` not listed) in `docs/QUESTIONS.md`.

## Not in this ticket
d02 part 2 (M01 terminology) and part 3 (M02 labs).

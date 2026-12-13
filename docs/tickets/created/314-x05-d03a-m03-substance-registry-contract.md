# [X05] d03 part 1: M03 substance registry contract and contract tests
Labels: autodev, test
Milestone: X05
Parent:

## Goal
Write the M03 contract, `openspec/contracts/m03/api.json`, for the ten substance registry routes of `backend/substances/urls.py` (substances, codes, name resolution, synonyms, review queue), and test the real responses against it so that API drift fails CI.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards":
- `product-walkthrough::broken-or-unmapped-contract`
- `product-walkthrough::api-drifts-from-its-contract`

## Acceptance
- `python3 tools/contracts/check.py` exits 0 and counts the m03 contract.
- `backend/tests/test_contract_m03.py` calls every described route and method for each status the contract lists.
- The contract's paths plus the list `PENDING_LATER_PARTS` equal the routes and methods of `backend/substances/urls.py` in both directions.
- A copy of the contract with a removed property, a changed type or a removed status makes the helper name the endpoint and the property or status.
- No `x-fhir`, `x-omop` or `x-code-system` value without a source in the repository; every `x-mapping: none` chosen for lack of a source has a question in `docs/QUESTIONS.md`.
- No endpoint change, no migration, no new dependency, no frontend change.

## Open points
Q1720 (no FHIR or OMOP mapping for the registry), Q1721 (no code-system URI, no coded field), Q1722 (statuses listed), Q1723 (shape of a `400`), Q1724 (one file for M03, parts still pending, `docs/CONTRACTS.md` row to add), Q1725 (`500` on a lone surrogate, ticket `m03-lone-surrogate-crashes-substance-endpoints.md`) in `docs/QUESTIONS.md`.

## Not in this ticket
The product and extraction routes, the protocols routes and the M04 routes (later parts of d03).

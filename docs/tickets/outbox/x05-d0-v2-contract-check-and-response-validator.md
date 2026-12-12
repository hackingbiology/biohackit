# [X05] d0: contract check and contract-test helper
Labels: autodev, test
Milestone: X05
Parent:

## Goal
Give every later contract task (d02, d03, d05 to d13) and every module slice (TG-e) a gate: a standard-library check of the per-module OpenAPI 3.1 contracts, and a pytest helper that validates a real API response against a contract.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards":
- `product-walkthrough::broken-or-unmapped-contract`
- `product-walkthrough::api-drifts-from-its-contract`

## Acceptance
- `python3 tools/contracts/check.py` exits 0 on the repository (no module contract exists yet); on each bad fixture in `backend/tests/fixtures/contracts/` it exits 1 and names the file and the schema.
- `backend/tests/contracts.py` `assert_matches_contract` raises an AssertionError naming the endpoint and the property when a response drifts; a path, method or status missing from the contract is a failure.
- `backend/tests/test_contracts.py` covers both scenarios; the drift test calls `GET /api/terminology/loinc/` through the Django test client.
- The check runs in CI and in `tools/autodev2/gates.sh`; format and keys are in `docs/CONTRACTS.md`.
- No new dependency, no migration, no frontend change.

## Open points
Q1570 (JSON, not YAML; file location), Q1571 (mapping values), Q1572 (coded-field marker), Q1573 (strictness) in `docs/QUESTIONS.md`.

## Not in this ticket
Any real module contract (d02, d03, d05 to d13).

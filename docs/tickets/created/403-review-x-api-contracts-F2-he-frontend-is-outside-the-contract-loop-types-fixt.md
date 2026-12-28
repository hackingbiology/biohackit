# [review] The frontend is outside the contract loop: types, fixtures and mocks are copied by hand and have already drifted

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium**
- Evidence:
  - Only comments link the frontend to the contracts: `frontend/src/lib/protocols.ts:6-7`,
    `frontend/src/lib/labs.ts:497`, `:592`. No frontend test, script or build step reads
    `openspec/contracts/`.
  - `frontend/e2e/fixtures/lab-report.json:7-28` lacks seven properties the contract requires of a
    report (`openspec/contracts/m02/api.json:866-883`: `import_name`, `import_source`,
    `import_format`, `import_format_version`, `created_at`, `original_sha256`, `original_size`) and
    the required `getbased_provenance` of every result (`:755-776`); it uses `"normalised_unit": ""`
    and two-decimal values where the API writes null and six or twelve decimals.
  - `frontend/e2e/fixtures/protocols.json:2` says "same shape as openspec/contracts/m03/api.json"
    but its protocols have no `history` and no `lineage_note`
    (`openspec/contracts/m03/api.json:2344-2361`).
  - `frontend/src/__tests__/auth.test.ts:15-26` asserts that `register()` returns tokens; the API
    answers the account (`backend/accounts/views.py:32`, `openspec/contracts/m00/api.json:21-27`).
  - Findings F1, F3, F17, F18 and F22 are all drift of this kind.
- Why it matters: `docs/CONTRACTS.md` promises that a contract never says more than the tests
  check, but that holds for the backend only. The mobile gate and the Jest suite run on bodies the
  API never sends, so a page can pass every gate and still misread the real answer.
- Suggested fix: validate every `frontend/e2e/fixtures/*.json` body and the bodies used in Jest
  mocks against the contract in CI (the helper of `backend/tests/contracts.py` already does the
  validation; a small Python test can load the fixtures). Later, generate the TypeScript types
  from `components.schemas` instead of writing them by hand.

Source: docs/audit/2026-12-27/cross/api-contracts.md

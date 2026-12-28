# [review] GET /api/services/ has no contract and sits outside every route guard

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium**
- Evidence: `backend/biohackit/api_urls.py:16`, `backend/core/services_status.py:45-51`; no
  `/api/services/` path in any `openspec/contracts/*/api.json`; caller
  `frontend/src/lib/services.ts:35` for the page `frontend/src/app/settings/page.tsx`. The route
  comparisons read one app URL file each (`backend/tests/test_contract_m00.py:118-124`,
  `backend/tests/test_contract_m04.py:248-251`, `backend/tests/test_contract_m03_protocols.py:310-320`),
  never the API root.
- Why it matters: the requirement "every endpoint its pages use"
  (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:11`) is not met for
  the settings page, and the promise "a new route fails until it is described"
  (`docs/CONTRACTS.md:53-54`) has a hole: any route added in `api_urls.py` passes unnoticed.
  `frontend/src/lib/services.ts:21-30` already hard-codes the two values `not_configured`, so the
  first real AI or OCR status will be shown as "could not be read".
- Suggested fix: describe the route (in M00 or in a small `x04` contract) with `ai` and `ocr` as
  enums that can grow; add one test that walks the resolver under `/api/` and compares it with the
  union of all contracts, so the guard no longer depends on where a route is mounted.

Source: docs/audit/2026-12-27/cross/api-contracts.md

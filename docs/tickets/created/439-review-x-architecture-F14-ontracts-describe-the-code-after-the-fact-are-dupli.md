# [review] Contracts describe the code after the fact, are duplicated per module, and their request schemas are unchecked and already wrong

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - "Written by hand from ... the responses the tests ... receive":
    `openspec/contracts/m00/api.json:6`. The helper validates response bodies only
    (`docs/CONTRACTS.md:91-92`).
  - Request schema against code: `ProtocolCreate` declares untyped items and
    `"additionalProperties": true` (`openspec/contracts/m03/api.json:2589-2594`, `:2614`) while its
    own description says "Unknown keys are a 400" (`:2555`), which is what the code does
    (`backend/protocols/services.py:305-307`). Seventeen request schemas of M03 carry
    `additionalProperties: true`.
  - One shipped route has no contract: `GET /api/services/`
    (`backend/biohackit/api_urls.py:16`, used by `frontend/src/lib/services.ts:35`). The check
    that a new route must be described walks one app's URL module
    (`backend/tests/test_contract_m00.py:120`), not the whole URL tree, so a route mounted in the
    project file is not seen.
  - A `$ref` must stay inside one file (`docs/CONTRACTS.md:159`), so `Error` and `AuthError` are
    defined five times (`openspec/contracts/m00/api.json:339`, `:348`;
    `openspec/contracts/m01/api.json:137`, `:146`; `openspec/contracts/m02/api.json:529`, `:538`;
    `openspec/contracts/m03/api.json:1340`, `:1349`; `openspec/contracts/m04/api.json:1140`,
    `:1153`) and
    `Source` twice with different required fields (`openspec/contracts/m01/api.json:190`,
    `openspec/contracts/m02/api.json:653`). The code has three shapes for the same source
    (`backend/core/views.py:86-94`, `backend/core/calculated_markers.py:37-38`,
    `backend/terminology/serializers.py:23-26`).
  - The API is described by hand in four places: `docs/api-*.md`, `openspec/contracts/*/api.json`,
    `docs/contracts/m0*.md`, and the TypeScript types (`frontend/src/lib/protocols.ts:6-7`), whose
    `Intervention` already lacks `product_id`, `units_per_day` and `genomic`
    (`frontend/src/lib/protocols.ts:17-30`). In the lab types `laboratory`, `method` and `device`
    are `string` (`frontend/src/lib/labs.ts:357-359`) where the contract says they may be null
    (`openspec/contracts/m02/api.json:785-790`).
- Why it matters: from M05 on the contract is meant to come first and backends "follow,
  implementing reviewed contracts" (`docs/ROADMAP.md:47-48`). A contract that cannot state shared
  types, is not checked on requests and is not the source of the client types cannot play that
  role.
- Suggested fix: a shared components file (allow references to it in the checker, or bundle
  before checking); request-body validation in the test helper; TypeScript types generated from
  the contracts by a small script in `tools/`; `docs/api-*.md` generated or retired.

Source: docs/audit/2026-12-27/cross/architecture.md

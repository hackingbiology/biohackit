# [review] Error bodies have many shapes and no machine-readable code; the web app matches English sentences

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - Shapes in the contracts: messages per field as lists (`openspec/contracts/m00/api.json:370-378`);
    one text under one key (`openspec/contracts/m04/api.json:1191-1204`,
    `openspec/contracts/m03/api.json:2707-2710`); a nested index map
    (`openspec/contracts/m02/api.json:618-646`); `code` plus `detail` on one route
    (`openspec/contracts/m00/api.json:587-598`); a refusal inside a `200`
    (`openspec/contracts/m02/api.json:1408-1436`, `backend/core/views.py:463-469`). The M03
    contract alone defines 14 refusal schemas.
  - Four ways for a service to report an error: DRF exceptions raised from service code
    (`backend/protocols/services.py:12-15`, `backend/protocols/facets.py:9`), `ValueError` mapped by
    a view helper (`backend/protocols/therapy_views.py:32-36`), a domain error with a dict
    (`backend/substances/services.py:23-28`), Django `ValidationError` from `save()`
    (`backend/core/views.py:262-275`). No project-wide exception handler exists
    (`backend/biohackit/settings.py:242-268`).
  - The client recognises refusals by their English text: `frontend/src/lib/therapies.ts:68-96`,
    `frontend/src/lib/nutrition.ts:82-95`, `frontend/src/lib/exercise.ts:62-72`,
    `frontend/src/app/intakes/IntakeRow.tsx:19-20`. Five copies of `refusalOf` exist
    (`frontend/src/lib/intakes.ts:105`, `frontend/src/lib/protocols.ts:109`,
    `frontend/src/lib/therapies.ts:98`, `frontend/src/lib/exercise.ts:75`,
    `frontend/src/lib/nutrition.ts:98`).
  - Unmatched API paths and unhandled errors answer with HTML pages
    (`docs/QUESTIONS.md:758`, Q1702; `docs/CONTRACTS.md:44-52`). Twelve tests pin a known `500`
    (`backend/tests/test_contract_m00.py:386`, `:404`; `backend/tests/test_contract_m01.py:516`;
    `backend/tests/test_contract_m02.py:2248`, `:2272`, `:2293`, `:2331`, `:2354`, `:2369`;
    `backend/tests/test_contract_m03.py:1052`, `:1692`;
    `backend/tests/test_contract_m03_protocols.py:1365`): the same input classes recur in each
    module because each view parses its body by hand.
- Why it matters: every new module adds a shape; a change of wording on the server silently
  breaks a message on the client; Italian and Chinese cannot be served from sentences (F22); an
  external agent or researcher client (M11, M12) cannot act on an error.
- Suggested fix: one envelope for every non-2xx answer (for example `code`, `detail`, and a list
  of `{path, code, params}`), produced by one exception handler; domain exceptions with stable
  codes in services; one body-parsing helper that refuses non-object bodies and text that cannot
  be stored; JSON answers for 404 and 500 under `/api/`.

Source: docs/audit/2026-12-27/cross/architecture.md

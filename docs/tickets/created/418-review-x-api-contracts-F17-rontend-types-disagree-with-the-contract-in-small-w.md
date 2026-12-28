# [review] Frontend types disagree with the contract in small ways

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence:
  - Null where the type says text: `frontend/src/lib/labs.ts:357-359`, `:365`, `:374` (`laboratory`,
    `method`, `device`, `normalised_unit`) against `openspec/contracts/m02/api.json:785-790`, `:813-818`;
    `frontend/src/lib/substances.ts:32` (`reason`) against `backend/substances/synonyms.py:154`.
    `frontend/src/components/LabReportView.tsx:295` therefore tests `normalised_unit !== ""`, a
    value the API never sends.
  - A value the API never sends: row status `inferred` (`frontend/src/lib/labs.ts:13`,
    `frontend/src/app/labs/import/page.tsx:128-129`, text at `frontend/src/lib/i18n.ts:555`) against
    `openspec/contracts/m02/api.json:1863-1866`.
  - A shape the API never sends: `frontend/src/lib/labs.ts:303-310` expects a list under `results`
    for a problem with the list itself; the API sends text (`backend/core/views.py:319-323`,
    `openspec/contracts/m02/api.json:628-633`), so "At most 200 results per report." is dropped and
    only the generic "fix the errors" line appears (`frontend/src/app/labs/new/page.tsx:137-143`).
  - Statuses the routes cannot give: 429 branches at `frontend/src/lib/labs.ts:525` and `:581` (the
    two routes are not rate limited).
- Suggested fix: covered by F2 (generated types); until then correct these four places.

Source: docs/audit/2026-12-27/cross/api-contracts.md

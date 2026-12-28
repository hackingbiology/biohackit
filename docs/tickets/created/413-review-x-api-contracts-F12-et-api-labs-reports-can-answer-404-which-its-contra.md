# [review] GET /api/labs/reports/ can answer 404, which its contract does not list

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: the list is paged with Django REST framework's page numbers
  (`backend/core/views.py:278-279`, `:309-311`), which answer 404 "Invalid page." for a page past
  the end or not a number; `openspec/contracts/m02/api.json:26-42` lists only 200 and 401, while the
  same behaviour is described for M01 (`openspec/contracts/m01/api.json:53-60`) and M04
  (`openspec/contracts/m04/api.json:199-208`, `:513-515`). No test asks for a missing page
  (`backend/tests/test_lab_report_list.py:118-131`, `backend/tests/test_contract_m02.py:691-694`).
- Why it matters: `frontend/src/lib/labs.ts:618-631` turns the 404 into a generic error and
  `frontend/src/components/LabReportList.tsx:110-117` offers "retry" on the same page, which cannot
  succeed once the list has become shorter (for example an import undone in another tab).
- Suggested fix: list the 404, test it, and let the page go back to page 1 on it.

Source: docs/audit/2026-12-27/cross/api-contracts.md

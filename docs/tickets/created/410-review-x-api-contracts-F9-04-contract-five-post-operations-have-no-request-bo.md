# [review] M04 contract: five POST operations have no request body, and five request schemas are orphans

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: no `requestBody` at `openspec/contracts/m04/api.json:31`, `:85`, `:211`, `:264`, `:398`,
  although the views read a body (`backend/protocols/therapy_views.py:94-101`, `:108-128`, `:161-166`,
  `:170-176`; `backend/protocols/daily_log_views.py:67-80`). The matching schemas exist but nothing
  references them: `TherapyTypeCreate` (`:1246`), `TherapyCreate` (`:1400`), `SessionWindow` (`:1514`),
  `SessionStateRequest` (`:1533`), `IntakeStateRequest` (`:1552`). The nutrition and exercise
  operations of the same file are wired (`:549`, `:696`, `:819`, `:999`).
  `tools/contracts/check.py` has no rule for either case.
- Suggested fix: add the five `requestBody` references; extend the check with "a schema nobody
  references" and "a POST, PUT or PATCH whose view reads a body has a `requestBody`".

Source: docs/audit/2026-12-27/cross/api-contracts.md

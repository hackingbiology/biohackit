# [review] The contracts do not say which operations need credentials in a form a tool can read

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F20` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: no `securitySchemes`, `security`, `servers` or `operationId` in any
  `openspec/contracts/*/api.json`; who may call is prose in `info.description` and in summaries
  (for example `openspec/contracts/m02/api.json:6`). The eight operations that read no credentials
  (register, token, refresh, demo personas, demo sign-in, public profile and the two public
  protocol reads; `backend/accounts/views.py:20-21`, `:38-39`, `:63-64`, `:132-133`,
  `backend/protocols/views.py:249-250`) can be told apart only by reading the summaries.
- Suggested fix: declare the two schemes (Bearer token, session cookie with the CSRF header) and
  put `security: []` on the public operations; let the check require one or the other on every
  operation, and let a test compare it with the view's permission classes.

Source: docs/audit/2026-12-27/cross/api-contracts.md

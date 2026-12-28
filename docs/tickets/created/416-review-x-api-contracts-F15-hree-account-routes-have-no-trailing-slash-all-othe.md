# [review] Three account routes have no trailing slash; all others have one

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: `backend/accounts/urls.py:13-15` (`me/username`, `demo/personas`, `demo/login`) against
  every other route; contract `openspec/contracts/m00/api.json:169`, `:221`, `:240`.
- Why it matters: `/api/me/username/` is a 404 while `/api/auth/me` is redirected, so a client
  cannot apply one rule; the development proxy needs both rewrite forms because of it
  (`frontend/next.config.ts:21-24`).
- Suggested fix: add the slash forms and keep the old ones as aliases until the pages are moved.

Source: docs/audit/2026-12-27/cross/api-contracts.md

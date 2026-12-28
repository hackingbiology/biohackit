# [review] frontend/src/lib/auth.ts and api.ts are a dead client with the wrong answer type

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: `frontend/src/lib/auth.ts:19-28` types the answer of `POST /api/auth/register/` as a
  token pair (it is the account, `backend/accounts/views.py:32`); `register`, `login` and
  `refreshToken` are imported only by `frontend/src/__tests__/auth.test.ts:3`; the comment at
  `:15-17` describes Next.js route handlers that a static export cannot have
  (`frontend/next.config.ts:38-46`); `frontend/src/lib/api.ts:25-31` spreads `init` after `headers`,
  so a caller that passes headers loses the JSON content type, and it sends no credentials.
- Why it matters: three contracted routes look "used by the frontend" in a search, and the next
  page that needs a helper may copy this one.
- Suggested fix: delete the three functions, `api.ts` and the test (keep `logout`), or rewrite them
  on the session pattern of the other files. Whether the three routes stay in the API at all is a
  separate decision (see the private file).

Source: docs/audit/2026-12-27/cross/api-contracts.md

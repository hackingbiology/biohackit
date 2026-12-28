# [review] A second sign-in library (djangorestframework-simplejwt) is installed and routed, but the web app does not use it

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** high. The security reasons are only in the private note (S1).
- **Evidence:**
  - `backend/pyproject.toml:12`; `backend/biohackit/settings.py:59`, `:243-246`, `:270-276`; `backend/accounts/urls.py:3`, `:8-10`.
  - `frontend/src/lib/auth.ts:19-47` defines `register`, `login` and `refreshToken`; the only importer is `frontend/src/__tests__/auth.test.ts:3`. The sign-in pages use the allauth API (`frontend/src/lib/allauth.ts`, `frontend/src/components/SignInForm.tsx:18`).
  - `openspec/changes/archive/m00b-low-friction-login/proposal.md:20`: "allauth only (+ existing simplejwt if still needed by headless token strategy)". No later document says it is still needed.
- **Why it matters:** two libraries do the same job. Only allauth is exercised by the product and carries the project's sign-in rules. The other one is kept alive by documentation (`docs/api-accounts.md:22-26`) and contract tests, and has to be watched, patched and reasoned about for no user benefit.
- **Suggested fix:** remove the package, its settings, the two token routes and the old `auth/register/` route, the three helper functions, and the matching lines of `docs/api-accounts.md` and `openspec/contracts/m00/api.json`. If scripts or agents need tokens (capability `agent-access`), design tokens that a signed-in user creates and can revoke.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md

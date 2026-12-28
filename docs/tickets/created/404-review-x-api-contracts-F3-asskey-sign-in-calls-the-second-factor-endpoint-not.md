# [review] Passkey sign-in calls the second-factor endpoint, not the passkey sign-in endpoint

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium** (latent today: `docs/user-guide.md:25` says a passkey cannot be added yet)
- Evidence: `frontend/src/lib/allauth.ts:126-140` reads and posts
  `/_allauth/browser/v1/auth/webauthn/authenticate`. In the installed django-allauth that path is
  the two-factor stage view (`allauth/headless/mfa/urls.py`, `AuthenticateWebAuthnView`), which
  answers 401 when no sign-in stage is pending (`allauth/headless/base/views.py:38-47`); the
  passwordless route is `auth/webauthn/login`, enabled by `backend/biohackit/settings.py:183` and
  the one the backend test calls (`backend/tests/test_login_providers.py:157-160`). No frontend
  test covers the call.
- Why it matters (by reading): the "Use a passkey" button of
  `frontend/src/components/SignInForm.tsx:80-89` can only end in the error text, also once
  passkeys can be added. The allauth routes are out of the contracts' scope
  (`docs/CONTRACTS.md:33-34`), so no guard saw it.
- Suggested fix: use `/auth/webauthn/login` for both calls; add a Jest test on the two URLs; list
  the seven allauth calls the pages make in a short "upstream API we rely on" table with one
  backend test each (config, code request, code confirm, session read, session delete, provider
  redirect, passkey sign-in).

Source: docs/audit/2026-12-27/cross/api-contracts.md

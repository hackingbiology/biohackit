# [review] A new person cannot create an account from the user interface (critical for first run)

Labels: review
Parent: #401

Part of #401

Finding `x-docs-onboarding-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- Evidence: the only form on `/sign-up` and `/sign-in` is `SignInForm`
  (`frontend/src/app/(auth)/sign-up/page.tsx:29`), which requests a sign-in code
  (`frontend/src/components/SignInForm.tsx:49-63`, `frontend/src/lib/allauth.ts:68-70`). The
  user guide itself says "An email code does not create a new account" (`docs/user-guide.md:10`)
  and a test pins that behaviour (`backend/tests/test_user_guide_doc.py:140-153`). The page
  title is "Sign in or create your account" (`frontend/src/lib/i18n.ts:27-28`) and an unknown
  address still gets "We sent a code to your email" (`frontend/src/lib/i18n.ts:35`,
  `frontend/src/components/SignInForm.tsx:56`). No frontend route exists for the links the
  server puts into e-mails (`backend/biohackit/settings.py:172-179`; no `frontend/src/app/account`).
- Why it matters: on a fresh `biohackit serve` instance no account exists and no forum
  connection is configured, so the first run ends on a form that cannot let anyone in.
- Suggested fix: build the sign-up step (or document the interim path) before the desktop guide.

Source: docs/audit/2026-12-27/cross/docs-onboarding.md

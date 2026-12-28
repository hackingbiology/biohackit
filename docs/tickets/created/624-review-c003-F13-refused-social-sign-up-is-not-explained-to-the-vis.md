# [review] A refused social sign-up is not explained to the visitor, and the code sign-in still sends "sign up" invitations

Labels: review
Parent: #401

Part of #401

Finding `c003-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: a11y-i18n · Severity: low
- Evidence: `backend/accounts/adapters.py:19-20`; `allauth/headless/socialaccount/internal.py:76-77`,
  `:100-106` (redirect to the callback address with `error=signup_closed`);
  `frontend/src/components/SignInForm.tsx:106-109` (the callback is `/today`); no file under
  `frontend/src` reads that `error` parameter (searched); `frontend/src/lib/i18n.ts:100`, `:112`, `:123`
  (the translated sentence exists, used only by `frontend/src/app/(auth)/sign-up/page.tsx:26`);
  `allauth/account/internal/flows/login_by_code.py:114-127` and `allauth/account/app_settings.py:537-538`
  (mail to unknown addresses, on by default); `backend/biohackit/settings.py:177` (its link is
  `FRONTEND_URL` + `/account/signup`; `frontend/src/app` has no such route).
- Scenario: on a demo instance with a provider configured, a visitor chooses "Continue with …"
  on the sign-in page, approves at the provider and returns to `/today?error=signup_closed…`; the
  app shows no message in any language. A visitor who types an address into the code form receives
  no code but an e-mail inviting them to sign up, on an instance where sign-up is closed, with a
  link to a page that does not exist.
- Fix: on return, read `error=signup_closed` and show the existing `signUpClosed` text in a status
  region, in every locale; set `ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS` to off in demo mode; point
  `HEADLESS_FRONTEND_URLS` at routes that exist.

Source: docs/audit/2026-12-27/files/c003.md

# [review] A provider that sends no e-mail cannot finish sign-up

Labels: review
Parent: #401

Part of #401

Finding `c003-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: low (by reading; no such provider is configured on any instance read here)
- Evidence: `backend/biohackit/settings.py:149` (e-mail required at sign-up), `:213` (WeChat provider);
  `allauth/socialaccount/app_settings.py:71-79`; `allauth/socialaccount/providers/weixin/provider.py:28-29`
  (no e-mail in its fields); `allauth/socialaccount/internal/flows/signup.py:86-88`, `:115-116` (no automatic
  sign-up, a pending sign-up that asks for the e-mail); `backend/accounts/adapters.py:14-20`; no caller of
  `auth/provider/signup` under `frontend/src` (searched); spec `openspec/specs/accounts-and-profiles/spec.md:78-79`.
- Scenario: a first sign-in with WeChat returns to the app with a pending sign-up that needs an
  e-mail address. The app has no screen for that step, so the sign-up cannot be completed.
- Fix: implement the pending social sign-up step in the user interface (ask for the address, then
  verify it), or decide in the social adapter how an account without e-mail is handled; a test with
  a provider payload that has no e-mail.

Source: docs/audit/2026-12-27/files/c003.md

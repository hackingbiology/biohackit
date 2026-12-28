# [review] Sign-in e-mails are English only and come from Django's default sender

Labels: review
Parent: #401

Part of #401

Finding `c003-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: a11y-i18n · Severity: low
- Evidence: `backend/accounts/adapters.py:9-11` (the account adapter changes nothing about mail);
  `allauth/account/adapter.py:181-186` (the sender is `DEFAULT_FROM_EMAIL`); no call that activates a
  language anywhere in allauth (searched); `backend/biohackit/settings.py:76-88` (no `LocaleMiddleware`),
  `:279-281`; no `LANGUAGES`, no `DEFAULT_FROM_EMAIL` and no `backend/templates` folder (searched;
  `settings.py:95` names the folder); `allauth/locale/` ships `it` and `zh_Hans`;
  `frontend/src/lib/allauth.ts:68-70` (the e-mail code is the sign-in of the user interface).
- Why it matters: the product rule is English, Italian and Chinese. The code e-mail, the
  verification e-mail and allauth's error texts are rendered in `LANGUAGE_CODE` for everyone,
  because nothing on the server reads the browser's language. With SMTP configured, the messages
  leave with Django's default sender address, which many mail servers refuse.
- Fix: add `LocaleMiddleware` and `LANGUAGES` (en, it, zh-hans) so that allauth's own translations
  follow `Accept-Language`; read `DEFAULT_FROM_EMAIL` from the environment; a test that a code
  request with an Italian `Accept-Language` produces an Italian subject. The change is in
  `settings.py`; it is listed here because the adapter is the project's mail hook for allauth.

Source: docs/audit/2026-12-27/files/c003.md

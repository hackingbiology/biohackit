# [review] A rejected forum callback is not logged and leaves the visitor at a dead end

Labels: review
Parent: #401

Part of #401

Finding `c004-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness. Severity: medium.
- Evidence:
  - `backend/accounts/providers/discourse_connect/protocol.py:16-17`, `:41-57`: the reason
    (`bad signature`, `unknown or reused nonce`, `nonce expired`, ...) exists only as the text
    of `InvalidPayloadError`.
  - `backend/accounts/providers/discourse_connect/views.py:32-33`: the exception goes to
    `render_authentication_error` and nowhere else. No module under `backend/accounts` or
    `backend/biohackit` uses `logging`; allauth's default `on_authentication_error` does
    nothing; its error template does not print the exception.
  - `protocol.py:52-57`: when the nonce was found but is expired, or `external_id` is missing,
    the exception does not carry the state id read at `:50`. The caller cannot pass it to
    allauth (`extra_context={"state_id": ...}`), so allauth cannot send the visitor back to the
    page the sign-in started from, and the stashed state stays in the session.
  - `backend/biohackit/settings.py:172-179`: the error address for headless mode is
    `FRONTEND_URL + "/account/login"`. The web app has `frontend/src/app/(auth)/sign-in/` and no
    `account/` route; `frontend/src/components/SignInForm.tsx` never reads `error` or
    `error_process`.
  - `backend/biohackit/settings.py:76-88`, `:279`: no `LocaleMiddleware`; allauth's own pages
    are always English.
- Failure scenario. The operator pastes a wrong shared secret. Every forum sign-in now fails
  with "bad signature"; nothing is written to any log. With server pages on (the default) the
  visitor sees allauth's English page "Third-Party Login Failure", status 401, with no link
  back. With `BIOHACKIT_HIDE_SERVER_PAGES` on, the visitor is redirected to
  `/account/login?error=unknown&error_process=login`, which the web app answers with its
  not-found page. The same happens to a visitor who needs more than ten minutes on the forum
  (password manager, second factor, creating a forum account): `protocol.py:12` and allauth's
  state both expire after 600 seconds.
- Suggested fix: log each rejection at warning level with the reason and never the payload;
  put the state id on the exception when it is known and hand it to
  `render_authentication_error`; point `socialaccount_login_error` at the real sign-in route
  and show a translated message there, with a way to try again.

Source: docs/audit/2026-12-27/files/c004.md

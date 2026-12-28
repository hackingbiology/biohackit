# [review] A failed forum sign-in never comes back to the app with a reason

Labels: review
Parent: #401

Part of #401

Finding `c005-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap (error handling that hides the cause; a11y-i18n)
- Severity: medium
- Evidence:
  - `backend/accounts/providers/discourse_connect/views.py:32-33` — `render_authentication_error` is called without `extra_context`. allauth's headless code can then not find the stashed state, so it does not know that the sign-in was started by the web app nor where to return. The text in `e` ("nonce expired", "bad signature", ...; `backend/accounts/providers/discourse_connect/protocol.py:41-57`) is neither logged nor passed on.
  - `backend/accounts/providers/discourse_connect/views.py:35` — `unstash_redirect_state` raises `PermissionDenied` when the state is missing or older than 10 minutes; nothing catches it, so the user gets a bare 403 after the nonce was already consumed.
  - `backend/biohackit/settings.py:171-179` — `HEADLESS_ONLY` is off by default; the error address for the web app is `FRONTEND_URL + "/account/login"`. The web app has no such page (its sign-in page is `frontend/src/app/(auth)/sign-in/page.tsx`) and no code reads an `error` parameter (`frontend/src/components/RequireSignIn.tsx:37-43` keeps only the path; `frontend/src/components/SignInForm.tsx` has no such read).
  - `backend/biohackit/settings.py:76-88` — no `LocaleMiddleware`; `backend/biohackit/settings.py:95` points to a `templates` folder that does not exist, so allauth's stock templates are used.
- Failure scenario: a member needs more than 10 minutes on the forum (for example to register there first), or presses Back after signing in, or the shared secret differs on the two sides.
  - Default mode: the member lands on allauth's stock page "Third-Party Login Failure" (status 401). It is in English only, is not part of the app's design, its `<html>` element has no `lang` attribute (WCAG 3.1.1), and its menu links lead to allauth's own sign-in and sign-up pages, not to the app. The confirmation page of `LoginView` (`backend/accounts/providers/discourse_connect/views.py:16-18`) uses the same stock layout.
  - Staging mode (`BIOHACKIT_HIDE_SERVER_PAGES` on): the member is redirected to `/account/login?error=unknown&error_process=login`, which the web app answers with its "page not found" page.
  - In both modes the reason is lost. The member cannot be told "it took too long, try again"; the operator sees at most "Unauthorized: <path>" in the log and cannot tell a wrong secret from a slow user.
  - The built-in providers (Google and the others) behave differently in the same app: allauth's own callback passes the state, so their failures return to the page that started the sign-in with `?error=...`.
- Suggested fix: follow allauth's `OAuth2CallbackView`. Read the state as early as possible and pass `extra_context={"state": state}`; treat `PermissionDenied` the same way; when the state is unknown, redirect to the web app's sign-in page, which is the only sign-in screen of the product. Send a distinct error code for "expired" and for "not valid". Log the reason at warning level, without the payload. In the web app: read `error` on the sign-in page and show a translated message with `role="alert"`; point `socialaccount_login_error` to a route that exists. Tests for each path.

Source: docs/audit/2026-12-27/files/c005.md

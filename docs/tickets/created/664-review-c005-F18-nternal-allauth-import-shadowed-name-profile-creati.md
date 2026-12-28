# [review] Internal allauth import, shadowed name, profile creation written four times, unused routes

Labels: review
Parent: #401

Part of #401

Finding `c005-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability
- Severity: low
- Evidence and reasons:
  - `backend/accounts/providers/discourse_connect/views.py:2` imports `login_not_required` from `allauth.account.internal.decorators`, a module allauth marks as internal, while `backend/pyproject.toml:13` accepts any allauth from 65.0. If an upgrade moves it, the provider's URL module no longer imports, and allauth imports that module while it builds the `/accounts/` routes, so the whole URL configuration fails to load. The decorator also does nothing here: no `LoginRequiredMiddleware` is installed (`backend/biohackit/settings.py:76-88`).
  - `backend/accounts/providers/discourse_connect/views.py:34` uses the local name `login`, which hides the view `login` defined on line 39.
  - `backend/accounts/providers/discourse_connect/views.py:16-18`: the web app never uses `LoginView` (it posts to allauth's headless redirect route, `frontend/src/lib/allauth.ts:97-116`), and no test requests it. With the server pages routed (the default) it works up to the forum and back, and then allauth sends the user to Django's default `/accounts/profile/`, which no route serves, because `backend/biohackit/settings.py` sets no `LOGIN_REDIRECT_URL`.
  - A profile is created in four places with four naming rules: `backend/accounts/serializers.py:55-56`, `backend/accounts/social.py:11-20`, `backend/accounts/management/commands/seed_demo.py:54-56`, `backend/demo/load.py:208`.
  - `backend/accounts/serializers.py:60-65`: `MeSerializer` is a `ModelSerializer` whose `email`, `username` and `is_public` are writable by default. It is only used for output today; bound to a write it would skip the username rules.
  - `backend/accounts/urls.py:8-11`: no page of the web app calls `auth/register/`, `auth/token/`, `auth/token/refresh/` or `auth/me/` (`frontend/src/lib/auth.ts:19-47` is imported only by tests; the app signs in through the allauth session). They are a second sign-in system to keep, document and test.
- Suggested fix: import the decorator from Django (or drop it), rename the local variable, set `LOGIN_REDIRECT_URL` to the web app (or answer 404 for `LoginView` when the web app is the only sign-in screen), one `ensure_profile` helper for all four places, `read_only_fields` on `MeSerializer`, and a decision whether the M00 routes stay.

Source: docs/audit/2026-12-27/files/c005.md

# [review] Account routes: no names, mixed trailing slashes, no throttle on the public profile

Labels: review
Parent: #401

Part of #401

Finding `c005-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability (and robustness)
- Severity: low
- Evidence: `backend/accounts/urls.py:8-16`; `backend/biohackit/settings.py:252-267` (rate scopes exist for other routes, for example `public_protocols`, used at `backend/protocols/views.py:251-252`; none for accounts); `backend/accounts/views.py:131-139`.
- Why it matters:
  - Six routes end with `/`, three do not (`me/username`, `demo/personas`, `demo/login`). A client that adds or drops the slash gets a 404 or, for a POST, a redirect that loses the body.
  - No route has a `name`, so nothing can use `reverse()`; tests and documents repeat the paths as text.
  - "me" lives under two prefixes: `auth/me/`, `auth/me/erase/` and `me/username`.
  - `GET /api/profiles/<slug>/` is open and has no rate limit, while the public protocol routes have one.
- Suggested fix: one rule for the slash, names for all routes, a throttle scope for the public profile route.

Source: docs/audit/2026-12-27/files/c005.md

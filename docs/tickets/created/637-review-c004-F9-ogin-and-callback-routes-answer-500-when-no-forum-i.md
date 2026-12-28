# [review] Login and callback routes answer 500 when no forum is configured

Labels: review
Parent: #401

Part of #401

Finding `c004-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug. Severity: low.
- Evidence:
  - `backend/accounts/providers/discourse_connect/urls.py:6-13`,
    `backend/accounts/providers/discourse_connect/apps.py:5-7` and
    `backend/biohackit/settings.py:65`: the provider app is always installed, so both routes
    always exist (allauth keeps provider routes even in headless-only mode).
  - `backend/biohackit/settings.py:224-235`: the forum is configured only when both variables
    are set.
  - `backend/accounts/providers/discourse_connect/views.py:24`: `get_provider` raises
    `SocialApp.DoesNotExist` when no app is configured; nothing catches it. The same call sits
    in allauth's `BaseLoginView.get_provider` for the login route.
  - `docs/QUESTIONS.md:611` states that the routes are reachable on staging and that no
    provider is configured there. `backend/tests/test_staging_container.py:445-446` checks only
    that the route resolves; `backend/tests/test_login_providers.py:126-131` checks only
    `/config` with zero providers.
- Failure scenario: on any instance without the two forum variables, which is the default and
  the staging setup, a request to `/accounts/discourse_connect/callback/` answers 500. So does
  `/accounts/discourse_connect/login/` when server pages are on.
- Suggested fix: catch `SocialApp.DoesNotExist` and `MultipleObjectsReturned` in both views and
  answer 404; add a test with `SOCIALACCOUNT_PROVIDERS={}`.

Source: docs/audit/2026-12-27/files/c004.md

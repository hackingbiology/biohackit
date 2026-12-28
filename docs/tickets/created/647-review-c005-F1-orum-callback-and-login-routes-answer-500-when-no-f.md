# [review] Forum callback and login routes answer 500 when no forum is configured

Labels: review
Parent: #401

Part of #401

Finding `c005-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness
- Severity: low
- Evidence:
  - `backend/accounts/providers/discourse_connect/views.py:24` — the provider is looked up before the `try`; nothing catches a missing provider app.
  - `backend/accounts/providers/discourse_connect/views.py:16-18` — `LoginView` inherits allauth's `BaseLoginView.dispatch`, which does the same lookup (after answering 404 when `HEADLESS_ONLY` is on).
  - `backend/biohackit/settings.py:65` — the provider app is always installed; `backend/biohackit/settings.py:224-235` — its credentials are optional; `backend/accounts/providers/discourse_connect/urls.py:6-13` — so the two routes always exist.
  - `backend/tests/test_staging_container.py:444-446` — the callback route is resolved in staging mode but never requested; no test calls either route without a configured forum.
- Failure scenario: on an instance without `RAPAMYCIN_NEWS_URL` and `RAPAMYCIN_NEWS_SSO_SECRET` (the default for a self-hosted or desktop instance; `docker-compose.staging.yml` sets neither), any visitor or crawler that requests `/accounts/discourse_connect/callback/` gets a 500: allauth's `get_app` raises `SocialApp.DoesNotExist`, which Django does not turn into a 404. `/accounts/discourse_connect/login/` does the same when the server pages are routed. Each request writes a traceback to the error log. The spec scenario "works with none configured" (`openspec/specs/accounts-and-profiles/spec.md:87-89`) is only met by the config endpoint.
- Suggested fix: in both views catch `ObjectDoesNotExist` and `MultipleObjectsReturned` from the provider lookup and raise `Http404`. Test both routes with `SOCIALACCOUNT_PROVIDERS={}`.

Source: docs/audit/2026-12-27/files/c005.md

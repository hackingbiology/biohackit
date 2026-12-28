# [review] The backend sends users to five frontend addresses that do not exist

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium**
- Evidence: `backend/biohackit/settings.py:172-179` (`HEADLESS_FRONTEND_URLS`:
  `/account/verify-email/{key}`, `/account/password/reset`, `/account/password/reset/key/{key}`,
  `/account/signup`, `/account/login`). The frontend has no `account` route: sign-in and sign-up
  are `frontend/src/app/(auth)/sign-in/page.tsx` and `frontend/src/app/(auth)/sign-up/page.tsx`
  (`/sign-in`, `/sign-up`). `backend/biohackit/frontend_views.py:22` treats `/account/...` as a page
  of the export, so the answer is the 404 page.
- Why it matters (by reading): an e-mail code asked for an address without an account is answered
  "code sent" by the page (`frontend/src/components/SignInForm.tsx:54-56`,
  `backend/tests/test_user_guide_doc.py:140`) while allauth mails a sign-up link built from
  `account_signup` (`allauth/account/internal/flows/signup.py:75-90`); a failed provider sign-in is
  redirected to `socialaccount_login_error` (`allauth/headless/socialaccount/internal.py:56`). Both
  land on a page that is not there.
- Suggested fix: point the five entries at real routes (`/sign-up`, `/sign-in`), or add the routes;
  add a test that every `HEADLESS_FRONTEND_URLS` value resolves to a route of `frontend/src/app`
  (the route list of `frontend/e2e/routes.json` can be reused).

Source: docs/audit/2026-12-27/cross/api-contracts.md

# [review] The interface has no sign-out control, so the "shared phone" protection never runs

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F24` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium. (Numbered after the private range because it was found late; it has no exploit detail to hide: any user of the interface sees it.)

**Evidence**
- A sign-out function exists and does the right two things, ending the session and clearing the page caches: `frontend/src/lib/auth.ts:49-58`, `frontend/src/lib/sw-routing.ts:29-36`.
- No page or component calls it. It is imported only by a test (`frontend/src/__tests__/session.test.ts:3`). The navigation has four links and none is sign-out (`frontend/src/components/BottomNav.tsx:16-21`); the "More" page lists nine sections and none is sign-out (`frontend/src/lib/i18n.ts:2106-2121`); the settings page has the username form and the services list only (`frontend/src/app/settings/page.tsx:39-89`).
- No session lifetime is set in `backend/biohackit/settings.py`, so the framework default applies.
- The caching decision was justified by sign-out: "on a shared phone nothing of the user stays in the cache after sign-out" (Q503, `docs/QUESTIONS.md:533`).
- The gap is written down but has no task: "No page calls `logout()` yet (there is no sign-out control)" (`docs/pwa.md:9`).

**Why it matters**
The app is a mobile-first installable page for health data. Without a sign-out, whoever next picks up the phone or sits at the computer has the lab reports, protocols and daily log open, for as long as the session lasts.

**Suggested fix**
Add a sign-out entry to the "More" page and the settings page that calls the existing function; set a session lifetime on purpose (shorter on shared-device mode if one is offered); list the open sessions in settings once the erasure and export controls are built there.

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md

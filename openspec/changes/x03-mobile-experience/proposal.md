# x03 — Mobile experience: mobile website first, installable app, phone-friendly features everywhere

## Why
Fabio, 2026-11-29: everything biohack.it defines must be usable as a mobile website and ideally as a mobile app, or at least with features that are comfortable on a phone for every part of the product.

The frozen criterion 3 in `docs/ROADMAP.md` already says "mobile-first PWA", and M00 added a viewport meta tag and `frontend/public/manifest.json`. Nothing checks it: no scenario names a phone width, no gate renders a page on a small screen, there is no service worker (so the app cannot be installed or opened offline), the icons the manifest points to are not in `frontend/public/`, and no feature is designed for one-hand use on a phone (logging an intake, marking a session, photographing a lab report). Without a gate, every new page can drift away from mobile use.

## What changes
- **A mobile gate for every page (cross-module, applies to M00–M13):** every route of the frontend is rendered at 320, 375 and 768 CSS px width. The gate fails on horizontal scrolling (WCAG 2.2 1.4.10 Reflow), on a touch target smaller than 24×24 CSS px (2.5.8 Target Size Minimum), on text that cannot be zoomed to 200 % (1.4.4) and on any axe-core violation. A new page is not done until it passes.
- **Installable PWA:** valid icons (including maskable), a service worker that caches the app shell and static assets, an offline page, an install prompt that the user can dismiss for good. No health data is cached by the service worker by default.
- **Phone-first features:**
  - a "Today" screen: what is due today (intakes, therapy sessions, exercise, measurements) with one-tap marking, reachable in at most two taps from any page;
  - capture from the camera: a lab report photographed or a PDF picked from the phone goes into the existing lab import with review (M02); no value is read from a photo without the user confirming it;
  - an offline queue for daily-log actions: marks done while offline are kept on the device and sent when the connection is back, with a visible "not yet sent" state and no silent overwrite on conflict;
  - reminders by Web Push, off by default, opt-in per reminder type; the notification text holds no health data ("You have 2 things due"), the details appear only inside the app.
- **Native app, staged:** stage 1 is the installable PWA (works on Android and on iOS 16.4+, including Web Push for installed apps). Stage 2, only after Fabio's OK, wraps the same Next.js app with Capacitor for the App Store and Google Play and adds import from Apple HealthKit and Android Health Connect. There is no second codebase (no React Native rewrite).

## Impact
- New capability `mobile-experience`; touches every frontend route and `tools/autodev2/gates.sh`.
- New dev dependency for the gate: `@playwright/test` with Chromium mobile emulation and `@axe-core/playwright` (dev only, not shipped). Default taken, see Q501.
- No change to the backend data model, except the push subscription model in TG-h.

## Decisions (defaults, not decisions — see docs/QUESTIONS.md Q501–Q507)
- Q501 dev dependency for the mobile gate; Q502 phone widths tested; Q503 what the service worker may cache; Q504 the offline queue keeps data on the device; Q505 Web Push and payload content; Q506 photo of a lab report and how values are read; Q507 native wrapper, developer accounts and store listing (outward action, needs Fabio).

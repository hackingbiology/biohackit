# Tasks — x03 mobile experience

Cross-module: once TG-b is merged, every later frontend task must pass the mobile gate. Kind "analysis" tasks can run in parallel lanes.

## TG-a Audit
- [ ] a1 (analysis) Inventory every frontend route and render it at 320/375/768 px; record horizontal scroll, small targets and axe findings per route in `docs/analysis/mobile-audit.md`; list missing icons. No code change.

## TG-b Mobile gate
- [x] b1 (code) Add `@playwright/test` and `@axe-core/playwright` as dev dependencies (Q501), a route list derived from `frontend/src/app`, and tests for the three checks at the widths of Q502. Add a `mobile` step to `tools/autodev2/gates.sh` and to `.github/workflows/ci.yml`. Pages that fail today are listed in an allowlist file that may only shrink. Done 2026-11-29: `tools/mobile/mobile_gate.py`, docs/mobile-gate.md; no route fails today, the allowlist is empty (Q526-Q530). The CI job has not run on GitHub yet.

## TG-c Make existing pages pass
- [ ] c1 (code) Fix the routes in the allowlist, one route group per task (auth, onboarding, labs, docs, ecosystem); remove each from the allowlist as it passes.

## TG-d Installable PWA
- [x] d1 (code) Icons generated from `brand/` sources (192, 512, maskable 512) in `frontend/public/icons/`; manifest test.
- [x] d2 (code) Service worker without a new runtime dependency: app-shell and static caching, offline page, no caching of `/api/` responses with user data (Q503); install prompt the user can dismiss for good. Done 2026-11-30: `frontend/public/sw.js`, `sw-routing.js`, `/offline`, install prompt; see docs/pwa.md (Q676).

## TG-e Today screen
- [x] e1a (code) Today API: GET /api/daily-log/today/?date= merges due intakes, therapy sessions and exercise sessions (reusing their schedules); POST /api/daily-log/intakes/<id>/state/ marks one intake via set_intake_state. Measurements are left out until M05 exists. `backend/protocols/today.py`, `backend/tests/test_today_api.py`
- [x] e1b (code) Frontend Today page with one-tap marking and a bottom navigation entry, on the e1a API. Done 2026-11-30: `frontend/src/app/today`, `lib/today.ts`, `components/BottomNav.tsx`; `/today` is in the mobile gate route list; planned measurements wait for M05.

## TG-f Offline queue
- [ ] f1 (code) Queue in IndexedDB for daily-log marks (Q504), idempotency key per mark so a replay stores one mark, "not yet sent" state, conflict view.

## TG-g Camera capture
- [ ] g1 (code) Import page accepts `image/*` with `capture` and PDF from the phone; photo handling per Q506 into the existing import review.

## TG-h Web Push reminders
- [ ] h1 (code) Push subscription model and opt-in settings per reminder type; VAPID keys from settings; payload test (Q505). Sending runs from the existing reminder computation; nothing is sent without opt-in.

## TG-i Native app (stage 2, blocked on Fabio, Q507)
- [ ] i1 (analysis) Evaluate a Capacitor wrapper of the same Next.js app: build steps, HealthKit and Health Connect plugins and their licences, store requirements (privacy labels, health-data rules), cost of developer accounts. No account is created and nothing is submitted.

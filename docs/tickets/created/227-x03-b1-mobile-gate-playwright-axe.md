# [X03] b1: mobile gate (Playwright + axe-core at 320, 375 and 768 px)
Labels: autodev, test
Milestone: unknown (no X03 milestone title is recorded in this repository)
Parent: unknown

Goal: a gate that renders every frontend route in Chromium at 320, 375 and 768 CSS px and fails on horizontal scroll, a touch target under 24×24 CSS px (WCAG 2.2 SC 2.5.8) or an axe-core violation, naming the route, the width and the check. Dev dependencies only (Q501); no page is changed.

Spec refs: openspec/changes/x03-mobile-experience, capability `mobile-experience`, requirement "Every page is usable on a phone" (scenarios: no horizontal scroll at 320 px, touch targets meet the minimum size, mobile gate blocks a page that fails).

Acceptance: `python3 tools/mobile/mobile_gate.py` exits 0 on the branch and lists the 14 routes at the 3 widths; a finding outside `frontend/e2e/mobile-allowlist.json` or an entry added to that file exits 1; exit 2 when the gate cannot run; `gates.sh` diff is append-only; the shared `frontend/node_modules` is untouched. Details: docs/mobile-gate.md; open points: Q526-Q530.

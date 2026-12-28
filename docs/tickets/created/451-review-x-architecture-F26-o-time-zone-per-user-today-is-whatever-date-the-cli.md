# [review] No time zone per user; "today" is whatever date the client sends

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F26` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: the server runs in UTC (`backend/biohackit/settings.py:280`); the client sends its
  local date (`frontend/src/lib/today.ts:29-33`); server checks use the UTC date with a one-day
  allowance (`backend/protocols/nutrition.py:44-47`, `:132-135`;
  `backend/protocols/therapy.py:207-208`); the cadence module has "no time zone"
  (`backend/core/cadence.py:6`).
- Why it matters: daily adherence, "overdue by N days", study timepoints and any server-side
  reminder need a defined day per user.
- Suggested fix: store an IANA time zone on the profile and compute the user's day on the server.

Source: docs/audit/2026-12-27/cross/architecture.md

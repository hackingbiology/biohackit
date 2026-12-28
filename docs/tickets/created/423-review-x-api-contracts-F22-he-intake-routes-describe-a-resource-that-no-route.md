# [review] The intake routes describe a resource that no route, job or loader can create

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F22` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium** (found last, hence the number; it belongs with F3 to F8)
- Evidence: the only code that creates an intake event is `generate_intake_events`
  (`backend/protocols/intake.py:26-62`), and a search of `backend/` finds it called from five test
  files only (`backend/tests/test_intake_events.py`, `test_daily_intake_schedule.py`,
  `test_today_api.py`, `test_intake_export.py`, `test_contract_m04.py`): no view, no job handler
  (no app registers one: `backend/jobs/registry.py:31` has no caller outside tests), no management
  command and not the demo loader (`backend/demo/load.py`). The readers only list stored rows
  (`backend/protocols/daily_schedule.py:73`, `backend/protocols/daily_log_views.py:67-68`). Compare the
  therapy sessions, which have their creating route (`backend/protocols/therapy_views.py:161-166`).
  A protocol item carries a free-text `schedule` and no cadence (`backend/protocols/facets.py:164-173`),
  while the function needs a typed cadence and a start date, so a caller has nothing to pass.
- Why it matters (by reading): on a real or a demo instance `GET /api/daily-log/intakes/`
  (`openspec/contracts/m04/api.json:344`) always answers empty groups, `POST
  /api/daily-log/intakes/{pk}/state/` (`:386`) can only answer 404, and `GET /api/daily-log/today/`
  never lists an intake. The page built on them (`frontend/src/lib/intakes.ts:115-159`, task note
  `openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:23`) passes its gates on a
  hand-written fixture (`frontend/e2e/fixtures/intakes.json`), which is the blind spot of F2. The
  roadmap's rule that a feature is done only when demo data show it cannot be met.
- Suggested fix: decide where the cadence of an intake comes from (a typed cadence per item of a
  protocol version, as a therapy has), then add the creating step (a route such as the therapy one,
  or creation when a protocol becomes active), describe it in the M04 contract and load demo
  intakes; until then say on the page that the list is not fed yet.

Source: docs/audit/2026-12-27/cross/api-contracts.md

# [review] With demo mode on, the seed account is listed as a fourth persona that has no data

Labels: review
Parent: #401

Part of #401

Finding `c003-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift · Severity: low
- Evidence: `backend/accounts/management/commands/seed_demo.py:1-7`, `:40-42`; `backend/accounts/views.py:44-55`;
  `backend/tests/test_demo_mode.py:136-145` (asserts that it is listed); spec `product-walkthrough/spec.md:41`
  ("exactly three personas"), `:74`, `:99`; `docker-compose.staging.yml:14`;
  `openspec/changes/x05-product-walkthrough/tasks.md:27`; `docs/architecture.md:13`;
  `frontend/src/content/architecture.json:28-31`.
- Scenario: task b3b turns demo mode on in the staging compose file, which already runs
  `seed_demo` at every start. `/demo` then shows "demo-user" beside the three personas; choosing
  it opens an account without a lab report, a protocol or an intake, the opposite of "every
  feature is shown by coherent demo data". The architecture table also calls `seed_demo` the
  "command that fills the staging site with demo data", which it does not do.
- Fix: retire `seed_demo` when `load_demo` takes over, or make it skip in demo mode, or leave its
  account out of the personas list; correct the row in `docs/architecture.md` (the JSON is generated
  from it).

Source: docs/audit/2026-12-27/files/c003.md

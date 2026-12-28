# [review] seed_demo is not limited to a demo database, and nothing reads is_demo when demo mode is off

Labels: review
Parent: #401

Part of #401

Finding `c003-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: spec-drift · Severity: medium
- Evidence: `backend/accounts/management/commands/seed_demo.py:31-43` (no check of `BIOHACKIT_DEMO_MODE`, none
  of existing non-demo users); `backend/demo/load.py:188-193` (the refusal the seed lacks);
  `backend/accounts/demo.py:11-12` (the guard runs only with demo mode on); `is_demo` is read only at
  `backend/accounts/views.py:44`, `:72`, `backend/accounts/demo.py:16`, `backend/demo/load.py:189` and by the seed
  itself (`seed_demo.py:45`); spec `product-walkthrough/spec.md:51-52`; `docker-compose.staging.yml:14`, `:28-29`.
- Why it matters: the spec says "Demo data SHALL be loaded only into a demo database … and no
  seed, reference range, statistic or export of a real instance SHALL read demo data". The seed
  creates an `is_demo` account whenever its two values are set, on any database, with demo mode on
  or off. An operator who derives a production compose file from the staging one (the only
  single-container example) and keeps the two values gets, at every start, a demo account with
  the demo password inside the real database. With demo mode off no guard notices, and no listing,
  public page or export tells its records from real ones (the banner exists only in demo mode).
  The mirror case is unguarded as well: demo mode turned off on a demo database leaves the demo
  accounts usable as ordinary accounts.
- Fix: give the seed the rule of `load_demo` (refuse when a non-demo user exists), or make it run
  only in demo mode; this needs the staging decision of task b3b first, because staging today has
  demo mode off and sign-up open (`docs/QUESTIONS.md` Q1398 already notes that its volume may hold
  non-demo users). Add the mirror check: with demo mode off, refuse or warn when `is_demo` users
  exist, or leave `is_demo` owners out of public listings and exports.

Source: docs/audit/2026-12-27/files/c003.md

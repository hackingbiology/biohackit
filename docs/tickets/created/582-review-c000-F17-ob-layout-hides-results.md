# [review] Job layout hides results

Labels: review
Parent: #401

Part of #401

Finding `c000-F17` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability · Severity: low
- Evidence: `.github/workflows/ci.yml:162-181`: the job named "Portability gate (no PostgreSQL/TimescaleDB-specific code)" also runs the demo stub inventory, the dataset check and the contract check; `docs/CONTRACTS.md:219` has to explain where the contract check lives. `:69-85` repeats `:16-32`, `:139-153` repeats `:105-118`. No job keeps files after a failure; the mobile gate prints only the last 3,000 characters of the browser run (`tools/mobile/mobile_gate.py:47`, `:215-216`).
- Why it matters: a portability violation stops the job before the three other checks run; a change to the setup has to be made in two places; a failure that only happens on GitHub has to be debugged from a log tail.
- Suggested fix: one job per check (they need no install, so the cost is small) or `if: always()` on the later steps; a matrix `database: [sqlite, postgres]` for the backend; upload the Playwright report with `if: failure()`.

Source: docs/audit/2026-12-27/files/c000.md

# [review] Neither workflow is covered by a test

Labels: review
Parent: #401

Part of #401

Finding `c000-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: test · Severity: medium
- Evidence: no file under `backend/tests/`, `backend/demo/tests/`, `frontend/src/__tests__/` or `tools/` names `ci.yml`, `tickets.yml` or `.github` (searched). By contrast each gate script has a test module (`backend/tests/test_mobile_gate.py`, `test_portability_gate.py`, …) and the Dockerfile and compose files are checked by `backend/tests/test_staging_container.py`.
- Why it matters: the ticket script is twenty lines of bash inside YAML with the defects F1 to F5; a test with a fake `gh` and a temporary git repository (as `backend/tests/test_portability_gate.py:273` builds one) would have shown them. Nothing detects that `ci.yml` and `tools/autodev2/gates.sh` drift apart (F9) or that a command named in `ci.yml` no longer exists.
- Suggested fix: move the script to `tools/tickets/` and call it from the workflow; test title-only files, a failed push, a re-run after a partial failure, an unknown milestone; add a static test that compares the CI steps with the gate list.

Source: docs/audit/2026-12-27/files/c000.md

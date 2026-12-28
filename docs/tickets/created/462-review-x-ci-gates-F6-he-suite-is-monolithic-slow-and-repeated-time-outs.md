# [review] The suite is monolithic, slow and repeated; time-outs do not stop the work

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- Duration (local state, one lane):
  - for the five tasks merged from 2026-12-25 to 2026-12-27, the time between the last review verdict and the push was 39, 40, 48, 48 and 63 minutes. That interval is one `gates.sh` run on the rebased branch;
  - one pytest run on SQLite reported "2966 passed, 5 skipped ... in 1062.49s";
  - implementer calls of 74 to 107 minutes with 3 to 6 turns, which is mostly one gate run inside the call.
  - `docs/digest/2026-12-27.md:4`: three tasks in 24 hours.
- The suite runs at least three times per task:
  - by the implementer (`tools/autodev2/prompts/implementer.md:14`);
  - by the orchestrator after every implementer round (`orchestrator.py:453-456`);
  - after the rebase (`:351`), and again when main moved in the meantime (`:357-358`).
- Inside one run pytest runs the whole backend suite up to three times: `gates.sh:23`, under coverage (`tools/coverage/changed_coverage.py:66-77`), and on SQLite (`gates.sh:71`). The first two use the same database. There is no parallel test runner (`backend/pyproject.toml:34-40`).
- Nothing is scoped to the change. A documents-only "analysis" task runs Playwright, mutmut (up to 30 minutes per call, `tools/mutmut/mutmut_gate.py:31`), Semgrep and both audits: `orchestrator.py:453-456` does not look at `kind`. Local state: on 2026-11-28 seven analysis tasks ended with "gates.sh ... timed out after 3600 seconds".
- "Main moved" restarts the whole suite (`orchestrator.py:357-358`), also when the new commits are bookkeeping: a ticket file moved by the Actions bot (`.github/workflows/tickets.yml:36-41`), a digest or a ticket written by the orchestrator (`orchestrator.py:521`, `:556`).
- Time-outs:
  - `orchestrator.py:113-117` and the gate scripts (`tools/mobile/mobile_gate.py:197-206`, `tools/mutmut/mutmut_gate.py:135-143`, `tools/semgrep/semgrep_gate.py:46-53`, `tools/mypy/mypy_gate.py:65-72`) use `subprocess.run(..., timeout=...)`. It kills the direct child only (not re-verified).
  - The grandchildren (pytest, Chromium, `next start`, mutmut workers) keep running. They also keep the slot lock they inherited from `gates.sh:6`.
  - Local state: 13 left-over `gate-fe-*.log` files in the temporary directory come from runs that ended before `gates.sh:29`.

**Why it matters**

- Gate time dominates the wall-clock time of a task (6 to 10 hours with one lane, local state). Each wasted round also costs an agent run.
- After a time-out the process tree goes on loading the host that was already too busy, and holds a gate slot.

**Suggested fix**

1. Run pytest once per database: one `coverage run -m pytest` gives both the test result and the coverage report. Consider pytest-xdist after the licence check.
2. Cache by content. Skip a step when the hash of its inputs is unchanged since the last green run: target, tests and lock for mutmut; scanned tree and rules for Semgrep; lockfiles for licences and audits; `data/landscape` for the landscape check; `frontend/` for the mobile gate. Print "skipped: inputs unchanged since <commit>". Every gate still applies to every task, but only changed inputs are paid for.
3. Give the implementer a fast tier (lint, types, unit tests, static checks). Run the full suite once before review and once on the rebased branch.
4. Do not restart for bookkeeping commits: compare the tree outside `docs/tickets/` and `docs/digest/`, or let step 2 skip what did not change.
5. Start the gates in their own process group and kill the group on time-out, in the orchestrator and in the gate scripts.

Source: docs/audit/2026-12-27/cross/ci-gates.md

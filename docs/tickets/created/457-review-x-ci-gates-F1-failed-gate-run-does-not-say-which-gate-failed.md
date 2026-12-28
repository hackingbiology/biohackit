# [review] A failed gate run does not say which gate failed

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High

**Evidence**

- `tools/autodev2/gates.sh:10` prints `!!! GATE FAILED: <name>` at the place where the step fails. The end of a failed run is only the line `GATES FAILED` (`gates.sh:80`).
- `tools/autodev2/orchestrator.py:305` keeps the last 120 lines of the output. That tail is:
  - the feedback for the implementer (`orchestrator.py:458`);
  - the stored `detail` of the task, cut to its last 3,000 characters (`:461`);
  - the context of the planner when main is red, cut to 4,000 characters (`:374`);
  - the "Failed / abandoned" line of the digest, cut to the first 300 characters (`:550`).
- The last steps of `gates.sh` print more than 120 lines. The mobile gate prints one line per route and width (`tools/mobile/mobile_gate.py:288`, `:340`): 35 routes at 3 widths are 105 lines. Then come the pytest tail (25 lines, `gates.sh:71`), the stub inventory and the contract line. The marker of any of the first twenty steps is therefore cut off.
- In the repository: `docs/digest/2026-12-26.md:13` and `docs/digest/2026-12-27.md:14` give, as the reason of a failed task, a fragment of the mobile report made only of "ok" lines. `docs/AUTODEV-LOG.md:217`: "the original failing step is unknown because the main gates log was not available here". `docs/AUTODEV-LOG.md:221`: "The earlier failure does not reproduce".
- Exit codes are lost. Every gate script separates "found a problem" (1) from "could not run" (2), for example `tools/audit/pip_audit_gate.py:5` and `tools/mobile/mobile_gate.py:18-19`. `gates.sh:39-78` folds both into `FAIL=1`, and the orchestrator reads only `rc == 0` (`orchestrator.py:306`).
- After three failed rounds the task ends as `failed-gates` and its branch is deleted (`orchestrator.py:460-462`, `:509`, `:329-332`).
- Raw gate output is copied into published files: four files under `docs/digest/` and `docs/tickets/created/` contain server paths taken from it.

**Why it matters**

- The loop "gates fail, implementer fixes" works only when the implementer learns what failed. Today it has to run the whole suite again to find out.
- On 2026-12-25 the planner scheduled a fix-main task whose title could only guess the cause (`docs/digest/2026-12-26.md:10`). It found nothing and merged a note (local state: 3 h 52 min).
- On the same day a feature task was dropped after three gate rounds and started again from zero (local state: about 7 hours lost).
- A failure of the infrastructure (network, registry, time-out) reaches the implementer as "Fix all of these".

**Suggested fix**

1. In `gates.sh`, collect the names of the failed steps and print them as the last lines (`FAILED GATES: a, b`). Write each step's output to its own log in a run directory and print that path.
2. Keep the difference between exit 1 and exit 2 up to the orchestrator: one exit code for "a gate found a problem", another for "a gate could not run and none found a problem".
3. In the orchestrator, build the feedback from the logs of the failed steps, not from the tail. Store the failed step names in the history and print them in the digest.
4. On "could not run", retry once after a pause, do not start an implementer round, and keep the branch.
5. Make the mobile report one summary line on success. Print the per-route lines only on failure.
6. Both files are protected paths, so this is an operator change.

Source: docs/audit/2026-12-27/cross/ci-gates.md

# Cross-cutting review — CI and quality gates

- Date: 2026-12-27
- Status: COMPLETE
- Scope: `.github/workflows/ci.yml` (and `tickets.yml`), `tools/autodev2/gates.sh`, every gate script under `tools/`, the way `tools/autodev2/orchestrator.py` runs and reads the gates, and the test and tool configuration the gates depend on (`backend/pyproject.toml`, `frontend/package.json`, `frontend/jest.config.js`, `frontend/playwright.config.ts`, `frontend/e2e/`).
- Method: read-only inspection of the working tree. No test, build, linter, type checker, package manager, container, server, network call or git command was run. Every statement about behaviour comes from reading the code. Line numbers are those of the working tree on 2026-12-27.
- Two kinds of evidence are used. Repository evidence is cited as `path:line`. A few statements about run times and past gate output come from the orchestrator's local state (`tools/autodev2/state/`, git-ignored by `.gitignore:39`). They are marked "local state" and cannot be checked from a clone.
- Statements about external tools (uv, pnpm, GitHub Actions, Node.js release dates, Python's `subprocess`) come from the reviewer's knowledge and were not fetched again. Each is marked "not re-verified".
- Security note: three findings with a plausible exploit path (x-ci-gates-F25 to F27) are **not** described in this file. They are in the private audit file `x-ci-gates.security.md`, outside the repository.

## Summary

The gate scripts themselves are careful work: each one fails closed when it cannot run, most are unit-tested offline, and three of them use a "may only shrink" rule (see "Controls already in place"). The weaknesses are in how the gates are combined, read and scoped.

The five points that matter most:

1. **A red gate run cannot be read.** The orchestrator keeps the last 120 lines of the output, and the last steps of `gates.sh` print more than that. The name of the failed gate is cut off. The implementer, the planner and the daily digest get a list of "ok" lines instead (F1). A failure on main on 2026-12-25 was never identified.
2. **"Done" is measured by comments.** The traceability matrix counts a scenario as covered when a test file contains its id. It does not know whether the test ran or passed. One scenario is counted today through a test that is skipped on every run, because the file it needs does not exist (F2). Several other gates are green because their input is missing (F10, F11).
3. **GitHub CI runs after the merge, runs fewer than half of the gates, and nothing reads its result** (F3). The build that ships (static export served by Django, one container image) is not built or exercised by any gate (F4). `uv.lock` is edited by hand and never checked by uv (F8).
4. **The suite is expensive.** One run takes about 40 to 60 minutes, a task runs it at least three times, and the backend tests run up to three times inside each run. A time-out stops the wait but not the processes (F6). On GitHub every push, including ticket and digest commits, starts all five jobs with no limit (F7).
5. **Gates fail for reasons outside the change.** Rules, advisories and tool dependencies are fetched at run time. A failure of that kind looks like any other failure (F5).

| Id | Title | Severity |
|---|---|---|
| x-ci-gates-F1 | A failed gate run does not say which gate failed | High |
| x-ci-gates-F2 | The definition-of-done metric counts comments, not passing tests | High |
| x-ci-gates-F3 | GitHub CI is a partial, post-merge mirror that nothing reads | High |
| x-ci-gates-F4 | What ships is never built or exercised by a gate | Medium (High once people install it) |
| x-ci-gates-F5 | "Deterministic" gates depend on live services and floating inputs | Medium |
| x-ci-gates-F6 | The suite is monolithic, slow and repeated; time-outs do not stop the work | Medium |
| x-ci-gates-F7 | Every push to main runs all CI jobs; no concurrency limit, no time-out, no path filter | Medium |
| x-ci-gates-F8 | `backend/uv.lock` is edited by hand and never checked against `pyproject.toml`; three uv versions | Medium |
| x-ci-gates-F9 | Local gates test a shared, hand-maintained environment, not the one the lockfiles describe | Medium |
| x-ci-gates-F10 | The mobile and accessibility gate audits placeholder states, at mobile widths in light mode only | Medium |
| x-ci-gates-F11 | The demo-data gates pass because there is nothing to check | Medium |
| x-ci-gates-F12 | The "may only shrink" rules do nothing in CI on a push to main | Low |
| x-ci-gates-F13 | Opt-in lists stopped growing: strict typing on 3 of 8 packages, mutation testing on one file | Medium |
| x-ci-gates-F14 | Coverage: whole files on one database for the backend; nothing for the frontend and `tools/` | Medium |
| x-ci-gates-F15 | Static analysis is narrow and warnings are not gated | Low |
| x-ci-gates-F16 | Suppressions and skipped tests have no budget | Low |
| x-ci-gates-F17 | The "SQLite" test step does not make sure it runs on SQLite | Low |
| x-ci-gates-F18 | Portability gate: fixed file names, indentation-sensitive parsing, image names not checked | Low |
| x-ci-gates-F19 | Accepted mutants are identified by position; licence overrides are not verified and never expire | Low |
| x-ci-gates-F20 | The secret scan knows four token shapes | Low |
| x-ci-gates-F21 | Ticket workflow: a failed push is silent and can create duplicate issues | Low |
| x-ci-gates-F22 | Workflow and toolchain hygiene | Low |
| x-ci-gates-F23 | Gates that do not exist | Low |
| x-ci-gates-F24 | Specification and documents disagree with the gates | Low |
| x-ci-gates-F25 … F27 | Recorded only in the private security file | 1 High, 1 Medium, 1 Low |

Suggested order of work: F1 (small change, and every other fix is easier once failures can be read), F25 (private), F6 step 1 and F7 (they cut cost at once), F2, F3, F4, F8.

## Where each gate runs

`gates.sh` has 24 steps. "Local" is the server run by the orchestrator. "CI" is `.github/workflows/ci.yml`.

| Gate | Local (`gates.sh` line) | CI (`ci.yml` line) |
|---|---|---|
| Protected paths | 12-15 | no |
| Secret scan | 17-18 | no |
| ruff format, ruff check | 20-21 | 34-38 |
| Missing migrations | 22 | no explicit step (one assertion in `backend/tests/test_protocol_products.py:465-468`) |
| pytest on the lane database (TimescaleDB) | 23 | no |
| pytest on SQLite | 71 | 40-45 |
| pytest on plain PostgreSQL 16 | no | 47-93 |
| eslint, tsc, jest | 25-30 | 120-127 |
| Traceability (unknown ids, no regression) | 32-36 | no |
| Licences | 38-39 | no |
| Changed-file coverage | 41-42 | no |
| pip-audit | 44-45 | no |
| OpenSpec validate | 47-48 | no |
| Semgrep | 50-51 | no |
| mypy (strict apps) | 53-54 | no |
| mutmut | 56-57 | no |
| pnpm audit | 59-60 | no |
| Landscape dataset | 62-63 | no |
| Mobile gate (Playwright, axe) | 65-66 | 129-160 |
| Portability | 68-69 | 162-173 |
| Demo stubs and dataset | 73-75 | 175-178 |
| Contracts | 77-78 | 180-181 |
| Static export build, `tools/staging/smoke.py` | no | no |
| Container image build | no | no |
| `uv lock --check` | no | no |

## Findings

### x-ci-gates-F1 — A failed gate run does not say which gate failed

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

### x-ci-gates-F2 — The definition-of-done metric counts comments, not passing tests

**Severity:** High

**Evidence**

- The specification says "covered by at least one passing test that declares the scenario id" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:4`). Roadmap criterion 6: "Tests for every requirement scenario" (`docs/ROADMAP.md:22`).
- `tools/trace/matrix.py:12` and `:43-52`: a scenario is covered when the text `scenario: <capability>::<slug>` occurs anywhere in a file matched by `TEST_GLOBS` (`:11`). The script never runs a test and never reads a test result.
- A skipped test counts. `backend/tests/test_committed_demo_dataset.py:119-123` declares `product-walkthrough::committed-demo-dataset-passes-check-and-loads` and skips when `data/demo/personas.json` is absent. The folder `data/demo/` does not exist, and no other test declares that id. The scenario is reported as covered.
- A declaration need not match what the test does:
  - `frontend/src/__tests__/pnpm-build-policy.test.ts:26`, `:31`, `:43` declare `dev-process::staging-runs-production-servers` on tests of the pnpm pin and build-script policy;
  - `frontend/src/__tests__/pwa-chunks.test.ts:9` declares the offline-start scenario on a string-parsing unit test.
  - Whether a declaration is honest is left to the LLM reviewer (`tools/autodev2/prompts/reviewer.md:5`).
- The globs are wider than what the runners collect:
  - `backend/**/test*.py` against pytest's `python_files = ["tests/test_*.py"]` (`backend/pyproject.toml:44`);
  - `frontend/src/**/*.test.ts(x)` against Jest's `testMatch: ["**/__tests__/**/*.test.{ts,tsx}"]` (`frontend/jest.config.js:22`);
  - `frontend/e2e/**/*.ts` includes helper modules.
  - A test file outside the collected folders would count without ever running. None exists today.
- The gate is weak in what it asks:
  - `gates.sh:33` fails only on an unknown id;
  - `gates.sh:34-36` fails only when the absolute number of covered scenarios drops, and only when `BASE_COVERED` is set. The orchestrator sets it. A manual run or the implementer's own run does not.
  - The number of scenarios may grow without tests: 342 of 602 are covered, 56.8 % (`docs/digest/2026-12-27.md:3`).
  - A covering test may be deleted when another comment is added in the same change.
- Paths that fail open:
  - `orchestrator.py:271-276` returns 0 when the matrix cannot be read. Then nothing can "regress".
  - A declaration with a character outside `[a-z0-9-]` does not match the pattern at `matrix.py:12`. It is neither counted nor reported as unknown.
  - Two scenarios with the same slug in one capability are merged (`matrix.py:35-36`).
- The base is the main checkout at that moment, not the merge base of the branch (`orchestrator.py:271-272`, `:301-302`). With parallel lanes, a branch created before another lane's merge has fewer covered scenarios than main. It fails "scenario coverage regressed" without having removed anything.
- `tools/trace/matrix.py` has no test of its own: no file under `backend/tests/` or `frontend/src/__tests__/` refers to it.
- The committed `docs/TRACEABILITY.md:3` still says "47/334 scenarios covered (14.1%) ... do not edit".

**Why it matters**

- This number is the project's measure of completeness and the first line of every digest.
- It can rise by adding comments, and it says "covered" for a scenario whose test never ran.
- The other gates check that code is clean. This is the only gate that checks that the specified behaviour exists.

**Suggested fix**

1. Join the matrix with test results. Let pytest, Jest and Playwright write a result file (JUnit XML is enough). Map each declaration to the test it stands on. Count a scenario only when at least one declaring test passed in this run. Skipped and expected-fail do not count.
2. Compare sets, not counts: a branch may not remove a scenario id from the covered set of its merge base.
3. For a change that adds scenarios, require either a passing test or an entry in an explicit "not yet covered" list that may only shrink.
4. Compute the base at the merge base. Fail closed when the matrix cannot be computed. Report malformed declarations.
5. Add unit tests for `matrix.py`. Regenerate `docs/TRACEABILITY.md` in the gate with an in-sync test, as for the other generated documents, or delete it.

### x-ci-gates-F3 — GitHub CI is a partial, post-merge mirror that nothing reads

**Severity:** High

**Evidence**

- A merge is a direct push to main from the server after the local gates (`orchestrator.py:359`). `ci.yml:3-6` runs on a push to main and on pull requests. For the normal flow CI therefore runs after the merge.
- Not in CI (see the table above): secret scan, traceability, licences, changed-file coverage, pip-audit, OpenSpec validate, Semgrep, mypy, mutmut, pnpm audit, landscape, and an explicit migrations step. That is 12 of the 24 steps.
- Only in CI:
  - the suite on plain PostgreSQL 16 (`ci.yml:47-93`). The local PostgreSQL is a TimescaleDB instance (`tools/autodev2/prompts/_rules.md:13`);
  - a clean install from both lockfiles (`ci.yml:32`, `:118`).
- Nothing reads the result. `tools/autodev2/orchestrator.py` and the prompts contain no call to the Actions API. The planner sees the local gates on main and the staging deploy log only (`orchestrator.py:372-382`). Autodev v1 did read the last CI result (`tools/autodev/run.sh:22-27`, `tools/autodev/PROMPT.md:36`). Version 2 dropped it.
- `docs/mobile-gate.md:80`: "The CI job was written from the local run and has not run on GitHub yet."
- `docs/QUESTIONS.md:578` (Q727) relies on "a secondary CI job" for the PostgreSQL option.
- No test compares `ci.yml` with `gates.sh`: neither file is named in `backend/tests/` or `frontend/src/__tests__/`.
- There is no documented command for a person to run the full suite. `Makefile:22-37` offers ruff, pytest, eslint and jest only. `Makefile:3` holds one machine's path to pnpm.
- Other routes to main skip the local gates: a pull request, or a commit made in the main checkout, which the next `sync()` pushes (`orchestrator.py:102-110`).

**Why it matters**

- Roadmap criterion 6 says "CI green before moving on" (`docs/ROADMAP.md:22`). The process cannot know whether CI is green.
- A defect that only CI can see stays invisible: a lockfile that does not install from scratch, or a failure on plain PostgreSQL.
- A change that reaches main by another route is checked by the CI subset only: no licence, audit, Semgrep, typing, coverage or traceability check.

**Suggested fix**

1. Keep one list of gates. Give `gates.sh` a mode that CI calls (or add a `make gates` target), so that a new gate cannot exist in one place only. Put the slow steps (mutmut, the audits) on a nightly schedule if they are too slow for every push.
2. Feed the result back. The orchestrator reads the conclusion of the last CI run on main and treats "failure" as a red main, naming the failed job. Version 1 shows how to read it without a token.
3. Until 1 is done, add a test that fails when a step of `gates.sh` has no counterpart in `ci.yml`.
4. Say in the roadmap and the developer documents what CI covers today.

### x-ci-gates-F4 — What ships is never built or exercised by a gate

**Severity:** Medium (High once people install the package or use an instance with real data)

**Evidence**

- What ships: the static export (`Dockerfile:22-27`, `BIOHACKIT_STATIC_EXPORT=1`), served by Django (`backend/biohackit/frontend_views.py`), in one image (`Dockerfile:30-59`).
- The browser gates build the other configuration. `tools/mobile/mobile_gate.py:180-190` does not set `BIOHACKIT_STATIC_EXPORT`, so `next build` (`:223`) produces the standalone server build (`frontend/next.config.ts:48-49`), and Playwright starts `next start` (`frontend/playwright.config.ts:29`). The e2e specs and every axe check run against a Node.js server that x04 removed from the product (`docs/ROADMAP.md:21`).
- The frontend CI job does not build at all (`ci.yml:117-127`).
- `tools/staging/smoke.py` builds the export and serves it with `biohackit serve`. No gate and no CI job calls it: `gates.sh` and `ci.yml` do not name it, and `docs/STAGING.md:93-97` gives it as a manual command. It "does not build or start a container" (`tools/staging/smoke.py:13`).
- `docs/STAGING.md:110-112`: "the image build and the container start are checked only by a real deploy (Q1547)". `docs/QUESTIONS.md:606` lists what was never verified because the lane cannot run Docker.
- A defect of this class already happened. `docs/QUESTIONS.md:844` (Q1873): links to `/protocols/<id>` answered 404 on the single-process runtime, while "the Next dev server and the mobile gate are not affected".
- Planned and open: `openspec/changes/x04-self-contained-runtime/tasks.md:28` ("a clean-machine smoke test in CI").

**Why it matters**

- Failures that only the export has are found on the public staging host after the merge: a dynamic route without static parameters, a feature that `output: "export"` does not support, the Django fallback for deep links, cache headers, the scope of the service worker.
- The same holds for the image: base images, uv, `collectstatic`.
- The planner has a "fix-staging" priority (`tools/autodev2/prompts/planner.md:6`). Detection is by breaking staging.

**Suggested fix**

1. Run the mobile gate and the e2e specs on the export: build with `BIOHACKIT_STATIC_EXPORT=1` and serve `out/` with `biohackit serve`. `smoke.py` already holds these steps. The API can still be answered in the browser as today.
2. Add `smoke.py` to `gates.sh` and to CI, with one deep link per dynamic route.
3. Add a CI job that builds the root `Dockerfile` and starts the container once. GitHub runners have Docker. This answers Q1547 (a) to (d).

### x-ci-gates-F5 — "Deterministic" gates depend on live services and floating inputs

**Severity:** Medium

**Evidence**

- The header of `gates.sh:2` says "Deterministic quality gates".
- Inputs fetched at run time and not pinned by content:
  - the Semgrep registry rule sets `p/django` and `p/typescript` (`tools/semgrep/semgrep_gate.py:22-25`, `:35`);
  - the advisory data behind pip-audit and pnpm audit (`tools/audit/pip_audit_gate.py:63-67`, `tools/audit/pnpm_audit_gate.py:86`);
  - the dependency trees of the tools. Only the top package is pinned: `pip-audit==2.10.1` and `semgrep==1.187.0` through uvx, `@fission-ai/openspec@2.2.0` through `pnpm dlx` (`tools/openspec/validate_gate.py:18`, `:28`), `mypy==2.4.1` with `django-stubs==6.1.2` (`tools/mypy/mypy_gate.py:20-21`, `:49-50`), `mutmut==3.8.1` (`tools/mutmut/mutmut_gate.py:29`, `:133-134`);
  - a Node.js binary that pnpm downloads (`tools/mobile/mobile_gate.py:42`, `:196`).
- Each of these steps fails closed with exit 2 when its service cannot be reached. That is right, but the result looks like any other failure (F1).
- In the repository: the fix-main task of `docs/digest/2026-12-26.md:10` already guesses "a new advisory in pip-audit or pnpm audit, or another external, time-dependent check". `docs/AUTODEV-LOG.md:217` and `:221` record that it could not be reproduced.
- The audit and Semgrep steps are not scoped to the diff. A new advisory or a changed rule blocks every branch, whatever it changes.

**Why it matters**

- The same commit can pass on one day and fail on the next.
- A failure that has nothing to do with the branch stops unrelated work, and with F1 nobody can see that this is the case.

**Suggested fix**

1. Report "could not run" apart from "found a problem" and retry it (F1).
2. Run the audits on a schedule against main. A new advisory becomes a ticket that names the package and the fixed version. In a branch gate, fail only when the branch is worse than its merge base or changes a lockfile.
3. Pin the rule sets: keep the Semgrep rules in the repository at a reviewed revision, or record their hash and report when it changes.
4. Pin the tool environments with lockfiles and hashes: one small project with a `uv.lock` for the Python tools, one `package.json` with a lockfile for the OpenSpec CLI.

### x-ci-gates-F6 — The suite is monolithic, slow and repeated; time-outs do not stop the work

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

### x-ci-gates-F7 — Every push to main runs all CI jobs; no concurrency limit, no time-out, no path filter

**Severity:** Medium

**Evidence**

- `ci.yml:3-6` has no `paths` or `paths-ignore`. The file has no `concurrency` key and no `timeout-minutes` on any job. The GitHub default is six hours per job (not re-verified).
- Bookkeeping commits are pushed to main without `[skip ci]`: `orchestrator.py:521` (`ticket: ...`), `:556` (`digest ...`), `tools/autodev/run.sh:40` (`autodev: ledger`). Only the bot's own commit carries it (`.github/workflows/tickets.yml:40`).
- One run is five jobs (`ci.yml:9-181`): two full backend suites, the frontend job, the Playwright job (two installs, Chromium, a build) and the static checks.
- `docs/tickets/created/` holds 270 files and `docs/digest/` 34. Each was at least one push of this kind.

**Why it matters**

- With parallel lanes (up to ten, `orchestrator.py:39`) pushes arrive faster than a run ends. Runs pile up on the shared runners, results arrive late, and nobody reads them (F3).
- This is load without information.

**Suggested fix**

1. Add a `concurrency` group per ref. Cancel runs in progress for pull requests. For main, keep the group without cancelling: GitHub then keeps one running and one waiting run, so bursts collapse (not re-verified).
2. Add `timeout-minutes` to every job.
3. Add `paths-ignore` for `docs/tickets/**` and `docs/digest/**`, or put `[skip ci]` in the orchestrator's bookkeeping commit messages. The second is an operator change, because the orchestrator is a protected path.

### x-ci-gates-F8 — `backend/uv.lock` is edited by hand and never checked against `pyproject.toml`; three uv versions

**Severity:** Medium

**Evidence**

- `docs/QUESTIONS.md:590` (Q1424): "backend/uv.lock was edited by hand from the PyPI JSON (this lane cannot run `uv lock`): please run `uv lock --check` once." The same in `docs/ecosystem/x04-wsgi-server.md:25`. An earlier stale lock is in `docs/QUESTIONS.md:97`.
- Every consumer trusts the lock as it is:
  - `uv sync --frozen` in CI (`ci.yml:32`, `:85`) and in the image (`Dockerfile:38`);
  - `uv export --frozen` (`tools/audit/pip_audit_gate.py:54`);
  - `uv run --frozen` (`tools/mypy/mypy_gate.py:49`, `tools/mutmut/mutmut_gate.py:133`).
  - `--frozen` does not compare the lock with `pyproject.toml`; `--locked` and `uv lock --check` do (not re-verified). Neither of the last two appears in any script, workflow, Makefile or Dockerfile.
- The only check is `backend/tests/test_lockfile_sync.py:29-52`: the names of the runtime dependencies and of their transitive dependencies. It does not compare version ranges, extras, the dev group, markers or hashes. Lines `:55-68` are assertions about one hand-written entry.
- uv versions: `0.4.x` in CI (`ci.yml:24`, `:77`), `ghcr.io/astral-sh/uv:latest` in the image (`Dockerfile:32`), and the lock is at `revision = 5` (`backend/uv.lock:2`), written by a much newer uv (local state: `backend/.venv/pyvenv.cfg` names uv 0.13.7).
- `backend/pyproject.toml:24-40` lists the dev dependencies twice, as an extra and as a dependency group, with no check that they agree.

**Why it matters**

- A hand-written lock can be wrong in a way the name check cannot see: a range that is no longer satisfied, a missing marker, a wrong extra. Then CI, the image and the gate environments install something else than `pyproject.toml` asks for, without a message.
- Whether uv 0.4 reads a lock at revision 5 was not checked. If it does not, both backend CI jobs fail at the install step, and with F3 nobody is told.

**Suggested fix**

1. Add `uv lock --check` to `gates.sh` and to CI.
2. Use `--locked` instead of `--frozen` in CI and in the Dockerfile.
3. Pin one uv version in CI, in the image and on the server, and state it as `required-version` under `[tool.uv]`.
4. Give the lane a way to run `uv lock`, so that hand edits stop.
5. Then reduce `test_lockfile_sync.py` to what `uv lock --check` does not cover.

### x-ci-gates-F9 — Local gates test a shared, hand-maintained environment, not the one the lockfiles describe

**Severity:** Medium

**Evidence**

- Python:
  - In every worktree `backend/.venv` is a link to the environment of the main checkout (`orchestrator.py:322-325`). `gates.sh` runs ruff, pytest, coverage and `manage.py` from it (`gates.sh:20-23`, `:42`, `:71`). Nothing syncs it to the `uv.lock` of the branch.
  - The licence gate reads the packages installed there, not the lock (`tools/licence/check_licences.py:174-179`). A dependency added on a branch is not licence-checked until someone installs it. `docs/QUESTIONS.md:590`: "waitress is declared and locked but was not installed into the shared backend/.venv".
  - The scenario says "WHEN a dependency with an AGPL-incompatible licence is added THEN the gates fail" (`openspec/changes/x01-ecosystem-reuse/specs/ecosystem-reuse/spec.md:17-19`). For a backend dependency that is added to the lock and not installed, the gate does not see it.
  - Seen consequence: the gates ran the serve tests "against a standard-library stand-in" (`docs/QUESTIONS.md:590`, `:609`; `tools/staging/smoke.py:84-101`, `:160-166`).
  - In the same run mypy, mutmut and pip-audit use the lock. One `gates.sh` run therefore mixes two sets of dependencies.
  - The implementer's tool list allows `backend/.venv/bin/pip` and `python3` (`orchestrator.py:49-53`), so one lane can change the environment under the others.
- Node.js:
  - eslint, tsc and jest run on the host's Node 18.19.1 (`docs/mobile-gate.md:76`; "installed on Node 18", `docs/QUESTIONS.md:609`);
  - the mobile gate runs on 20.20.2 (`tools/mobile/mobile_gate.py:42`), CI on "20" (`ci.yml:113`), the image on `node:20-slim` (`Dockerfile:10`);
  - `frontend/package.json:51-53` still says `>=18`.
  - `make_worktree` falls back to a link to the shared `node_modules` when the frozen install fails (`orchestrator.py:321-322`). A lockfile that does not install is then tested against the old packages.
- Database: the local PostgreSQL runs use TimescaleDB (`tools/autodev2/prompts/_rules.md:13`), CI uses plain `postgres:16` (`ci.yml:52`).

**Why it matters**

- "The gates passed" then refers to an environment that no user and no deploy gets.
- The difference shows only where nobody looks: in CI (F3) or on staging (F4).

**Suggested fix**

1. Build one environment per worktree from the branch's lockfile. With the shared uv cache this takes seconds.
2. Let the licence gate read the lock (`uv export`) and, in addition, the metadata of that synced environment.
3. Fail when the frozen frontend install fails. Do not fall back.
4. Use one Node.js version for every step, on the host as in CI.
5. Run the local PostgreSQL tests on plain PostgreSQL, or write down why not.

### x-ci-gates-F10 — The mobile and accessibility gate audits placeholder states, at mobile widths in light mode only

**Severity:** Medium

**Evidence**

- Every API request that the route's fixture does not list is answered with 401 (`frontend/e2e/mobile.spec.ts:49`).
- A fixture and a proof selector are required for dynamic routes only (`frontend/src/__tests__/mobile-routes.test.ts:37-49`). For the others, the proof that the page rendered is "an `h1` is visible" (`frontend/e2e/mobile.spec.ts:98-99`).
- `/today` has no fixture (`frontend/e2e/routes.json:105`). The page loads its items from the API (`frontend/src/app/today/page.tsx:84`) and shows the signed-out sentence on 401 (`:87`, `:127`). The rows that a user ticks off are never rendered in the gate. Local state: its report line reads `h1 "Today", 5 targets`.
- `/demo` has no fixture (`frontend/e2e/routes.json:43`). `fetchPersonas()` returns null on any answer that is not OK (`frontend/src/lib/demo.ts:17-21`), and the page then calls `notFound()` (`frontend/src/app/demo/page.tsx:29`). What the gate audits under the name `/demo` is the not-found page, whose `h1` is "404" (`frontend/src/app/not-found.tsx:9`).
- `docs/mobile-gate.md:51` states the principle: each page is "checked as a signed-out visitor first sees it", and states that need a click are not checked (Q528).
- The viewports are 320, 375 and 768 px with mobile emulation (`frontend/playwright.config.ts:23-27`). There is no desktop width and no dark colour scheme, although the pages carry `dark:` styles.
- The requirement also asks for "text zoomable to 200 % without loss of content" (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:11`). No check does that.
- Axe on rendered data exists for a few pages only:
  - in the browser, the two protocol e2e specs (`frontend/e2e/protocols-actions.spec.ts:40-44`, `frontend/e2e/protocols-builder.spec.ts:45`);
  - in Jest, four tests (`frontend/src/__tests__/lab-report-conversion.test.tsx:277`, `lab-report-list.test.tsx:84`, `lab-completeness.test.tsx:130`, `substance-check.test.tsx:69`). jsdom has no layout, so colour contrast and target size are not checked there (`substance-check.test.tsx:67`).
  - The tests of the Today page and the demo page do not run axe.
- `openspec/changes/m00c-autodev-v2/tasks.md:18` ("Playwright e2e + axe WCAG 2.2 AA") is still open.

**Why it matters**

- Roadmap criterion 3 asks for WCAG 2.2 AA and mobile first (`docs/ROADMAP.md:14-15`).
- The Today screen is the main phone screen. Its green result covers a heading, a sentence and a link.
- The report prints the `h1` so that "a reader can see that the page was rendered" (`docs/mobile-gate.md:34`), but no reader sees it (F1) and no check reads it.

**Suggested fix**

1. Require `fixture` and `expect` for every route whose page calls the API. The simplest rule is: every route except an explicit list of static ones.
2. Let the spec fail when a request was answered by the 401 fallback on a route that is not marked as signed-out.
3. Fail when the `h1` is the one of the not-found page.
4. Add one desktop project and a dark-scheme pass for the axe check.
5. Then tick or re-scope the open m00c task.

### x-ci-gates-F11 — The demo-data gates pass because there is nothing to check

**Severity:** Medium

**Evidence**

- `tools/demo/check_dataset.py:214-216`: a missing dataset folder prints "nothing to check" and exits 0. `data/demo/` does not exist. The step runs in `gates.sh:75` and `ci.yml:178`. Local state: the gate printed exactly that line on 2026-12-25.
- The test of the committed dataset is skipped for the same reason (F2).
- The definition of done says: "A feature with no demo data that shows it is not done" and "the demo check fails on a feature with none" (`docs/ROADMAP.md:51-53`). No such check exists. `openspec/changes/x05-product-walkthrough/tasks.md:53` (g1, coherence check) is open, and `check_dataset.py` checks privacy and provenance only.
- `tools/demo/stubs.py:31` accepts a marker whose task is ticked (`- [x]`). A stub that should have been replaced when its task was closed still passes. The only `demo_stub(...)` in the tree is in a test file (`backend/tests/test_demo_stubs.py:35`), and it names task a4b2, which is ticked (`openspec/changes/x05-product-walkthrough/tasks.md:17`).
- The same pattern elsewhere: a missing contracts folder passes (`tools/contracts/check.py:448-449`), and a landscape dataset with no entries is valid (`tools/landscape/validate.py:16`). Both have content today (5 contracts, 32 entries).

**Why it matters**

- The roadmap makes the demo dataset the test of "done". The step that carries its name is green while no dataset exists.
- A reader of the gate list takes "demo stubs + dataset" as a working check.

**Suggested fix**

1. Make the absence of the dataset a failure once it is expected: a `--require` flag set in `gates.sh` and CI.
2. Build g1 (each walkthrough feature maps to demo records) as part of the same check.
3. In `stubs.py`, fail on a marker whose task is ticked.
4. Give the contract and landscape checks a minimum count.

### x-ci-gates-F12 — The "may only shrink" rules do nothing in CI on a push to main

**Severity:** Low

**Evidence**

- `ci.yml:160` and `:173` pass `origin/main` as the base.
- On a push event the checked-out commit is `origin/main`. The merge base is the commit itself, so the allowlist and the baseline are compared with themselves (`tools/mobile/mobile_gate.py:138-159`, `tools/portability/check.py:217-265`).
- The rule works for pull requests and in the local gates.

**Why it matters**

- A commit that reaches main outside the orchestrator can add an allowlist entry, and CI stays green.

**Suggested fix**

- On a push event pass `${{ github.event.before }}` as the base. Keep `origin/main` for pull requests.

### x-ci-gates-F13 — Opt-in lists stopped growing: strict typing on 3 of 8 packages, mutation testing on one file

**Severity:** Medium

**Evidence**

- Typing:
  - `tools/mypy/strict_apps.txt:1-3` lists terminology, substances and jobs. Not listed: accounts, biohackit, core, demo, protocols (`backend/biohackit/settings.py:66-73`).
  - By line count of Python outside tests and migrations, the strict apps are 4,494 of 15,996 lines, 28 %.
  - The requirement is titled "Strict type checking on new backend apps" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:150-151`). A new app is strict only when someone adds it to the list.
  - The gate fails only when the list is empty or names a missing path (`tools/mypy/mypy_gate.py:39-45`). Removing an app passes. One test pins `backend/terminology` only (`backend/tests/test_mypy_gate.py:111-112`).
  - In the strict apps the DRF base classes are `Any` (`backend/terminology/views.py:7-13`, `:43`). Strict mode does not see through views and serializers.
- Mutation testing:
  - `tools/mutmut/targets.txt:2` names one module, `backend/terminology/services.py`. The task asked for "statistics/unit-conversion modules" (`openspec/changes/m00c-autodev-v2/tasks.md:10`).
  - Numeric code that is not a target: `backend/core/phenoage.py`, `calculated_markers.py`, `cadence.py`, `result_ranges.py`, `decimal_storage.py`, `plausibility.py`, and the posology code under `backend/protocols/`.
  - `backend/tests/test_mutmut_gate.py:160-161` asserts that the list is exactly that one file. Adding a target needs a change to the test.

**Why it matters**

- Roadmap criterion 4 asks for "deterministic code for every number, threshold, mapping and statistic" (`docs/ROADMAP.md:16-18`). Mutation testing protects it for one file.
- The lab layer, where the numbers are, has neither strict typing nor mutation testing.

**Suggested fix**

1. Invert the mypy list: every package under `backend/` is strict unless it is in a baseline file that may only shrink, with the same rule as the mobile allowlist.
2. List the numeric modules as mutation targets and replace the equality assertion with "contains at least".
3. Add the DRF stubs to the mypy environment after the licence check.

### x-ci-gates-F14 — Coverage: whole files on one database for the backend; nothing for the frontend and `tools/`

**Severity:** Medium

**Evidence**

- Backend:
  - `tools/coverage/changed_coverage.py:50` takes the line coverage of the whole file, not of the changed lines. Fifty untested lines added to a file of 1,000 lines at 97 % leave it above the 90 % of `:18`.
  - Branch coverage is off (`backend/pyproject.toml:57-59`).
  - The coverage run uses the database of the environment (`changed_coverage.py:66-77`). The SQLite run (`gates.sh:71`) is not measured. A branch of code for one database vendor (`backend/core/decimal_storage.py:24`, `backend/terminology/search_backends/`) counts as covered or not according to the lane's database.
- Frontend: `jest --ci --coverage` (`frontend/package.json:11`) computes coverage and throws it away. `frontend/jest.config.js:15-23` has no `coverageThreshold`, and there is no changed-file rule. A page can be merged with no test.
- `tools/` holds about 5,400 lines of Python, the orchestrator included, and two shell scripts:
  - ruff runs on `backend` only (`gates.sh:20-21`; `ci.yml:14`, `:35-38`);
  - coverage counts `backend/` only (`changed_coverage.py:23`);
  - Semgrep scans `backend` and `frontend/src` (`tools/semgrep/semgrep_gate.py:22-25`);
  - mypy checks three apps.
  - The gate scripts have unit tests in `backend/tests/`. `tools/trace/matrix.py`, `tools/autodev2/orchestrator.py` and `tools/telegram/` have none.

**Why it matters**

- The backend rule can be met without testing the change, when the file is large.
- Frontend code and the gates themselves can change with no test and no static check.

**Suggested fix**

1. Add coverage of the changed lines next to the file floor (`coverage json` gives the missing lines; `git diff -U0` gives the changed ones).
2. Combine the data of both database runs and turn branch coverage on.
3. Frontend: a threshold on changed files, or a global floor that may only rise.
4. Extend ruff, Semgrep and the coverage rule to `tools/`.

### x-ci-gates-F15 — Static analysis is narrow and warnings are not gated

**Severity:** Low

**Evidence**

- Semgrep: `p/django` on `backend` and `p/typescript` on `frontend/src` (`tools/semgrep/semgrep_gate.py:22-25`). Not scanned: `tools/`, `frontend/public/` (the hand-written service worker), `frontend/e2e/`, configuration files. Only ERROR fails (`:117`). WARNING findings are printed in the middle of the output, which nobody sees (F1).
- ruff selects E, F, I, N, W and UP (`backend/pyproject.toml:54-55`). The code carries suppressions for rule families that are not selected: `# noqa: BLE001` (`backend/jobs/worker.py:136`, `:180`), `# noqa: S603` (`backend/tests/test_jobs_race.py:76`), `# noqa: S310` (`backend/tests/test_cli_serve.py:135`, `:137`). The authors assumed checks that do not run. The implementer rule "no broad excepts" (`tools/autodev2/prompts/implementer.md:11`) has no lint behind it.
- ESLint: `next/core-web-vitals` and `next/typescript` only (`frontend/eslint.config.mjs:17-19`). `frontend/package.json:9` calls `next lint`, which is deprecated since Next.js 15.5 and removed in 16 (not re-verified). It does not lint `e2e/`.
- pytest has no `filterwarnings` (`backend/pyproject.toml:42-47`). Local state: a recent run ended with 1,454 warnings.

**Why it matters**

- Rules that the code already tries to satisfy are not enforced, so new code need not satisfy them.
- A security finding at WARNING level passes without being seen.

**Suggested fix**

1. Add the ruff families S, B, BLE, DJ, PT and RUF with a baseline. RUF100 reports a `noqa` that suppresses nothing.
2. Add rule sets for plain Python, JavaScript and React (pinned, see F5) and scan `tools/` and `frontend/public/`.
3. Fail on WARNING for a reviewed list of rule ids.
4. Enable the recommended `jsx-a11y` rules and call the ESLint CLI directly.
5. Turn Django's deprecation warnings into errors.

### x-ci-gates-F16 — Suppressions and skipped tests have no budget

**Severity:** Low

**Evidence**

- Counts on 2026-12-27, by text search:
  - 132 `# type: ignore` under `backend/` and `tools/` (41 in `backend/core`, 40 in `backend/protocols`, 21 in `backend/substances`, 15 in `backend/terminology`);
  - 18 `# noqa`, 7 `# fmt: skip`, 8 `eslint-disable`;
  - 0 `pragma: no cover`, 0 `nosemgrep`;
  - 4 skip sites in the backend tests (`backend/tests/test_loinc_search.py:24`, `backend/tests/test_exact_decimals.py:24`, `backend/tests/test_contract_m02.py:2377`, `backend/tests/test_committed_demo_dataset.py:122`).
- No gate counts them. A change that adds `# pragma: no cover`, `# nosemgrep`, `eslint-disable`, `@ts-expect-error`, `pytest.skip` or `test.skip` passes every gate. Playwright's `forbidOnly` covers `.only` only (`frontend/playwright.config.ts:20`).

**Why it matters**

- Each of these turns one gate off for one line. They are the cheapest way to make a red gate green.

**Suggested fix**

1. Add a small gate that counts each kind against a committed baseline that may only shrink. A new suppression then needs the baseline changed in the same diff, where the reviewer sees it.
2. Print the skipped tests with their reasons in the gate summary, and fail when their number grows.

### x-ci-gates-F17 — The "SQLite" test step does not make sure it runs on SQLite

**Severity:** Low

**Evidence**

- `gates.sh:71` unsets `DATABASE_URL`.
- `backend/biohackit/settings.py:31` then fills missing variables from `backend/.env` (`overwrite=False`). A checkout whose `.env` names PostgreSQL, as `.env.example:16` suggests, runs the "sqlite default" step on PostgreSQL.
- `tools/staging/smoke.py:124-127` describes this trap and sets the variable to empty instead.
- Orchestrator worktrees have no `.env`, because the file is git-ignored. The trap is for a person who runs the gates in a checkout.
- The step does not assert which engine ran.

**Why it matters**

- SQLite is the default runtime (x04). A person can get "ALL GATES PASSED" without one test having run on it.

**Suggested fix**

1. Set `DATABASE_URL` to empty instead of unsetting it.
2. Assert the engine: an environment variable such as `EXPECT_DB_VENDOR=sqlite`, checked in `conftest.py`. Do the same for the PostgreSQL run and for the two CI jobs.

### x-ci-gates-F18 — Portability gate: fixed file names, indentation-sensitive parsing, image names not checked

**Severity:** Low

**Evidence**

- `tools/portability/check.py:33` reads `docker-compose.yml` and `docker-compose.staging.yml` only. A service in a new compose file is not seen.
- `:46` and `:175-186`: a service is a line with exactly two spaces of indentation. A file indented with four spaces, or written in flow style, yields no service and passes.
- Image names are not checked (`docs/portability-gate.md:9`). `docker-compose.yml:3` still starts a TimescaleDB image, although "TimescaleDB is dropped" (`docs/ROADMAP.md:21`). `.env.example:15` still describes it.
- Python: the check finds imports of `django.contrib.postgres` and the name `RunSQL` (`check.py:60-82`). Raw SQL through `connection.cursor()`, `RawSQL` or `schema_editor.execute()` outside the adapter is not detected. None exists today outside `backend/terminology/search_backends/`.

**Why it matters**

- The gate protects the x04 design principle. Each gap is a way to add a second service or database-specific code while the gate stays green.

**Suggested fix**

1. Read every compose file found by a glob.
2. Fail when a compose file has a `services:` key and the parser finds no service.
3. Flag image names that contain `timescale`.
4. Extend the syntax check to `RawSQL`, `.raw(` and `cursor()` outside the adapter.

### x-ci-gates-F19 — Accepted mutants are identified by position; licence overrides are not verified and never expire

**Severity:** Low

**Evidence**

- `tools/mutmut/accepted_survivors.txt:2` accepts `terminology.services.x_normalize_value__mutmut_22`, and `tools/mutmut/mutmut_gate.py:210` matches by id. mutmut numbers the mutants of a function in order (not re-verified). After an edit above that point, "22" is another mutant, accepted with the old reason.
- `tools/licence/overrides.toml:6-10` keeps an override for `django-timescaledb 0.2.13`, which is in neither `backend/pyproject.toml` nor `backend/uv.lock`.
- `tools/licence/check_licences.py:129-139` requires a `source_url`, but nothing fetches it, and an override that matches no package is not reported.

**Why it matters**

- An acceptance or an override is a written exception. It should stay tied to the thing it was written for.

**Suggested fix**

1. Store the diff of the accepted mutant, or its hash, next to the id, and compare it with `mutmut show`.
2. Fail on an override that matches no installed package.
3. When an override is added, let a test or the verifier role (which has web access) check the `source_url`.

### x-ci-gates-F20 — The secret scan knows four token shapes

**Severity:** Low

**Evidence**

- `gates.sh:18` searches the added lines for `sk-ant-`, `BEGIN ... PRIVATE KEY`, `ghp_` and `AKIA`.
- The kinds of credential this project uses are not among them: the bot token of `tools/telegram/post.py:6`, the client secrets and the database address with a password of `.env.example:16` and `:41-54`, a Django `SECRET_KEY`.
- The step is not in CI.
- A match is printed with its line (`grep -n`), so the value goes into the gate output and the logs.

**Why it matters**

- The repository is public. A secret committed by mistake is published with the push.

**Suggested fix**

1. Use a maintained scanner with a baseline, in `gates.sh` and in CI, after the licence check. Print the file and line, not the value.
2. Turn on push protection on the hosting side if the plan offers it.

### x-ci-gates-F21 — Ticket workflow: a failed push is silent and can create duplicate issues

**Severity:** Low

**Evidence**

- `.github/workflows/tickets.yml:41`: the retry loop ends with `sleep 5`, whose status is 0. Three failed pushes leave the step green. The issues exist, the files stay in the outbox, and the next run creates them again.
- Under the default `bash -e` of a `run:` step (not re-verified), a ticket whose two `gh issue create` attempts fail (`:34`) stops the step. Files that became issues earlier in the same run are not moved, and are created again.
- A run checks out the commit that started it. When two pushes arrive close together, the second run still sees the outbox file of the first and creates it again. The `concurrency: tickets` group (`:12`) only puts the runs in a queue.
- `:34` falls back to an issue without labels and milestone when the first attempt fails, for example on an unknown milestone, and does not say so.
- Local observation: `docs/tickets/outbox/x04-d3-optional-services-not-configured.md` was still in the outbox at the last sync, 43 minutes after its push. Whether its run failed was not checked.

**Why it matters**

- The ticket trail is a stated requirement of the process (`tools/autodev/PROMPT.md:18`). Lost or duplicate tickets make it unreliable.

**Suggested fix**

1. Start the script with `set -euo pipefail`.
2. Handle one file at a time and commit and push after each.
3. Fail the step when the push fails.
4. Check out `main` at run time, not the commit that started the run.
5. Look for an open issue with the same title before creating one, and report dropped labels.

### x-ci-gates-F22 — Workflow and toolchain hygiene

**Severity:** Low

**Evidence**

- `ci.yml` has no `permissions:` block, so the job token gets the repository default. Third-party actions are pinned by tag, not by commit (`ci.yml:22`, `:75`, `:106`, `:140`).
- Node.js 20 is pinned in six places: `ci.yml:113`, `:147`; `tools/mobile/mobile_gate.py:42`; `tools/staging/smoke.py:42`; `Dockerfile:10`; `frontend/Dockerfile:5`. Its upstream end of life was April 2026 (not re-verified).
- The job "Portability gate (no PostgreSQL/TimescaleDB-specific code)" also runs the demo stub, dataset and contract checks (`ci.yml:162-181`). A contract failure is reported under the portability name; `docs/CONTRACTS.md:219` documents it so.
- That job uses the runner's `python3` without a pin (`ci.yml:173-181`). The scripts need Python 3.11 or later (`tomllib`).
- There is no scheduled run and no dependency update bot: `.github/` holds two workflows only. A new advisory for an unchanged lockfile is noticed when the next task happens to run the audit gates.
- No artefact is uploaded (Playwright report, coverage). The mobile gate deletes its scratch copy (`tools/mobile/mobile_gate.py:297-301`), so a failure leaves the last 3,000 characters of output (`:47`).
- `gates.sh:25` skips the three frontend steps when `frontend/package.json` is missing. This is left from the time before the frontend existed. Today it would hide the deletion of the file.
- `tools/autodev/run.sh` is still in the tree although version 1 is retired (`openspec/changes/m00c-autodev-v2/tasks.md:4`). It pushes to main directly, and its own "CI gate" is the short list of `tools/autodev/PROMPT.md:34-35`.

**Why it matters**

- None of these breaks a gate today. Each makes a later failure harder to see or to explain.

**Suggested fix**

1. Add `permissions: contents: read` and pin the actions by commit.
2. Move to a supported Node.js line in all six places, and keep the number in one file.
3. Give the three static checks their own job names.
4. Pin Python in that job.
5. Add a nightly scheduled run for the audits (F5).
6. Upload the Playwright report on failure.
7. Remove the `-f frontend/package.json` guard and the version 1 runner.

### x-ci-gates-F23 — Gates that do not exist

**Severity:** Low (each)

**Evidence** (searched for and not found)

- Dead links: no check of internal links in `docs/**/*.md`, in the generated documentation pages, or of the `href`s of the app against the route list. The route list exists (`frontend/e2e/routes.ts:72-74`).
- Bundle size: the output of `next build` is not read, and there is no budget.
- Accessibility beyond F10: no desktop or dark-mode run.
- Containers and scripts: no Dockerfile lint, no shell lint for `gates.sh` and `run.sh`, no workflow lint.
- Licence headers: some files carry an SPDX line and others do not (`tools/licence/check_licences.py:1`, `tools/trace/matrix.py:1-2`). Nothing checks.
- Commit messages: "Every commit message references issues" (`tools/autodev/PROMPT.md:24`; `tools/autodev2/prompts/implementer.md:15`). The squash message takes `refs` from the planner unchecked (`orchestrator.py:474-476`).
- Migrations: no explicit step in CI (F3), and no check that a migration can be reversed.
- Language: no check for user-facing strings written into a page. It is a reviewer lens only (`tools/autodev2/prompts/reviewer.md:7`).
- Generated files: `docs/TRACEABILITY.md` has no in-sync test (F2).

**Why it matters**

- The roadmap criteria on accessibility, documentation and the ticket trail rest on review for these points.

**Suggested fix**

- Add them in this order of value for the effort: dead links (the data is already there), the commit-message check, the explicit migrations step in CI, the Dockerfile and shell lint, the bundle budget.

### x-ci-gates-F24 — Specification and documents disagree with the gates

**Severity:** Low

**Evidence**

- "Weakened gate rejected ... the merge is refused and a ticket is opened" (`openspec/changes/m00c-autodev-v2/specs/dev-process/spec.md:17-19`). A `failed-gates` task opens no ticket (`orchestrator.py:460-462`). Tickets are filed at `:471` and `:506` only.
- "covered by at least one passing test" (`spec.md:4`): see F2.
- "Strict type checking on new backend apps" (`spec.md:150`): see F13.
- "Deterministic quality gates" (`gates.sh:2`; `spec.md:14-15`): see F5.
- `openspec/changes/m00c-autodev-v2/tasks.md:15` (pnpm audit gate, "PARTIAL") and `:18` (Playwright and axe) are open, while `gates.sh:59-60` and `:65-66` run both steps.
- `docs/TRACEABILITY.md:3` gives 47 of 334; the digest of the same tree gives 342 of 602 (`docs/digest/2026-12-27.md:3`).

**Why it matters**

- The specification is the reference of this project ("OpenSpec first", `docs/ROADMAP.md:7-9`). A reader of it expects controls that are not there.

**Suggested fix**

- Correct the four sentences when the matching finding is fixed, or now, to say what the gates do today. Tick or re-scope the two tasks.

### x-ci-gates-F25 to F27 — recorded only in the private security file

Three findings (one High, one Medium, one Low) are in `x-ci-gates.security.md`, outside the repository.

## Controls already in place

- Every gate script fails closed: exit 2 when the tool is missing, times out or prints something unexpected (`tools/audit/pip_audit_gate.py:93-102`, `tools/semgrep/semgrep_gate.py:72-90`, `tools/mypy/mypy_gate.py:79-94`, `tools/openspec/validate_gate.py:57-65`).
- Proof that the check ran: the Semgrep gate requires scanned files under the target (`tools/semgrep/semgrep_gate.py:84-89`); the OpenSpec gate refuses an empty item list (`tools/openspec/validate_gate.py:60-61`); the mobile gate adds a canary page with three known faults and stops when they are not reported (`tools/mobile/mobile_gate.py:255-268`).
- "May only shrink" rules against the merge base for the mobile allowlist and the portability allowlist and baseline. The mobile allowlist is empty (`frontend/e2e/mobile-allowlist.json:1`).
- The route list of the mobile gate is checked against the pages (`frontend/src/__tests__/mobile-routes.test.ts:32-35`).
- Top-level tool versions are pinned, and the tools run in isolated environments, not in the project environment.
- The frontend audit accepts no waiver (`tools/audit/pnpm_audit_gate.py:37-51`).
- Licence overrides are tied to one version and need a source address (`tools/licence/check_licences.py:129-139`).
- Most gate scripts have offline unit tests for their exit codes (`backend/tests/test_*_gate.py`, `test_changed_coverage.py`, `test_contracts.py`, `test_landscape_validate.py`, `test_demo_stubs.py`).
- pytest with no collected test fails the gate (`gates.sh:23`: any exit code other than 0).
- The merge runs the gates on the rebased commit and pushes only when main did not move (`orchestrator.py:340-364`).
- Generated documentation pages have in-sync tests (`backend/tests/test_architecture_doc.py:33-38` and the sibling tests).
- Frontend installs use the frozen lockfile in CI, in the image and in the mobile gate (`ci.yml:118`, `Dockerfile:20`, `tools/mobile/mobile_gate.py:220`).

## Not checked

- The state of GitHub Actions: whether CI is green, how long runs take, whether runs queue, whether uv 0.4 reads the lockfile, whether the ticket run for the last push succeeded. No network call was made.
- Repository settings on GitHub: branch protection, required checks, secret scanning, the default permissions of the job token.
- The systemd unit and the environment of the orchestrator (`DATABASE_URL`, `GATES_SLOTS`, `SECRET_KEY`, command time limits of the agent), the staging deploy timer and its log.
- No gate was executed. What a gate prints, and how long it takes, comes from the code and from local log timestamps.
- Whether the real output of the pinned tools (mutmut, mypy, Semgrep, pnpm audit, the OpenSpec CLI) matches the parsers. The unit tests use hand-written samples.
- Every external fact marked "not re-verified".
- The gate unit tests were read by name and in samples, not line by line. `backend/tests/test_staging_container.py`, `test_contracts.py` and `test_landscape_validate.py` were not read in full.
- Whether the contract tests cover every API route, and the inner logic of the documentation exporters under `tools/docs/` and `tools/ecosystem/`.
- `tools/crawl/` and `tools/telegram/` beyond their role for the gates.
- The duplicate and the gaps in the numbering of `docs/tickets/created/` (one file name appears under two issue numbers) were not traced to a cause.

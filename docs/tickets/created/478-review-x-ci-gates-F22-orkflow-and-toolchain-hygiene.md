# [review] Workflow and toolchain hygiene

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F22` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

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

Source: docs/audit/2026-12-27/cross/ci-gates.md

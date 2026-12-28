# [review] Nothing reads the CI result

Labels: review
Parent: #401

Part of #401

Finding `c000-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: medium
- Evidence: `docs/ROADMAP.md:22` ("CI green before moving on"); `openspec/changes/m00c-autodev-v2/proposal.md:10` ("100% = every row covered, and CI is green"); the retired v1 runner passed the last CI result to the agent (`tools/autodev/run.sh:22-29`), the v2 orchestrator pushes (`tools/autodev2/orchestrator.py:359`) and has no such step; `docs/QUESTIONS.md:66`, `docs/STATE.md:106` and the three unticked items at `openspec/changes/m00-foundations/tasks.md:121-123` record that CI on GitHub was not confirmed, and no later confirmation is recorded in `docs/`; `docs/mobile-gate.md:80` says the mobile job "has not run on GitHub yet".
- Why it matters: every commit goes straight to main, so a red CI blocks nothing and informs no part of the process. The scenario "the job exits non-zero on any failure, blocking the merge" (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:54`, `:60`) cannot hold for direct pushes. CI is also the only place where the code runs on a fresh install of the locked dependencies: the local gates use a shared environment that has lagged behind the lockfile (`docs/QUESTIONS.md:590`, `:698`).
- Suggested fix: the server has no token, so let the workflow report: a last job with `if: failure() && github.ref == 'refs/heads/main'` that opens or updates one `ci-red` issue and closes it on the next green run; have the orchestrator read the public runs API before it picks a task, as v1 did; show the status badge in the README.

Source: docs/audit/2026-12-27/files/c000.md

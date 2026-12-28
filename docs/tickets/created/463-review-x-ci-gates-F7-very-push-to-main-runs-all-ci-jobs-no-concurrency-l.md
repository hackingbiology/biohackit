# [review] Every push to main runs all CI jobs; no concurrency limit, no time-out, no path filter

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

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

Source: docs/audit/2026-12-27/cross/ci-gates.md

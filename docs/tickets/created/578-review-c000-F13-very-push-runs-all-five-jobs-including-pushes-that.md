# [review] Every push runs all five jobs, including pushes that only add a ticket or a digest

Labels: review
Parent: #401

Part of #401

Finding `c000-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness (load) · Severity: medium
- Evidence: `.github/workflows/ci.yml:3-6` (no `paths-ignore`, no `concurrency`); no job sets `timeout-minutes` (GitHub's default is six hours); `:151-157` with `tools/mobile/mobile_gate.py:219-224` (the mobile job installs the dependencies twice, downloads Chromium with system packages and a second Node on every run). Ticket and digest commits are separate pushes without code (`tools/autodev2/orchestrator.py:519-522`, `:555-557`): `docs/tickets/created/` holds 91 review tickets and 34 digests, each committed and pushed on its own, so about 125 pushes that changed no code each started the full pipeline (the runs themselves were not checked).
- Why it matters: runner time and queueing on GitHub grow with the number of commits, not with the amount of code changed; a hung server or browser can hold a runner for hours.
- Note: `[skip ci]` cannot be used on these commits, because it would also skip `tickets.yml`.
- Suggested fix: `paths-ignore: ['docs/tickets/**', 'docs/digest/**']` under `on.push` in `ci.yml` (no test reads those folders); a `concurrency` group per ref, cancelling superseded runs on pull requests; `timeout-minutes` on every job; cache `~/.cache/ms-playwright` by Playwright version; drop the first install of the mobile job.

Source: docs/audit/2026-12-27/files/c000.md

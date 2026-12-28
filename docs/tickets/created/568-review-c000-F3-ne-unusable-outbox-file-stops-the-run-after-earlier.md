# [review] One unusable outbox file stops the run after earlier issues were created, and does so on every later run

Labels: review
Parent: #401

Part of #401

Finding `c000-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness (missing validation) · Severity: medium
- Evidence: `.github/workflows/tickets.yml:20` (no `shell:` key, so GitHub runs the script with `bash -e`); `:22-37` (issues are created inside the loop, the moves are committed only at `:38-41`); `:27`; `:34`.
- Failure scenarios:
  - A file that holds only a title, or a title and header lines with no blank line: `grep -v` selects no line and exits 1, the assignment at line 27 fails and `bash -e` stops the step.
  - A body longer than GitHub accepts for an issue (65,536 characters): both `gh issue create` calls at line 34 fail. The largest ticket so far is `docs/tickets/created/224-digest-2026-11-29.md` (42,892 bytes); the digest embeds up to 40 lines of `docs/QUESTIONS.md`, whose entries are single lines of several kilobytes (`tools/autodev2/orchestrator.py:544`).
  - An empty first line (blank title), or GitHub's limit on creating content quickly when many files are queued.
  - A manual run (`workflow_dispatch`, line 8) started on a branch other than main: nothing restricts the job to main, so issues are filed from that branch's outbox and line 41 then rebases that branch onto main and pushes it.
- Effect: the files that sort before the bad one were already filed and are filed again on every later run; the files after it are never filed; the bad file has to be removed by hand.
- Suggested fix: validate every file before creating anything (non-empty title, body within GitHub's size limit, header values); handle a failure per file (`::error file=…::`, continue, exit non-zero at the end); record each success at once (commit per file, or the marker of F1); pass the body with `--body-file`.

Source: docs/audit/2026-12-27/files/c000.md

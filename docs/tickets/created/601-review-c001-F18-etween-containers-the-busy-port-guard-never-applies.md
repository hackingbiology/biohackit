# [review] Between containers the busy-port guard never applies

Labels: review
Parent: #401

Part of #401

Finding `c001-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** robustness (concurrency) / low. Known as a general question: `docs/QUESTIONS.md:600` (Q1526: "Should `serve` refuse to start when another `serve` already uses the data directory (a lock file)?"), `:603` (Q1529 a).
- **Evidence:** `cli.py:138-149` (the jobs are recovered and started "only once the address is bound", so that a start refused for a busy port touches no job) and `:190-198` (the busy-port exit);
  `backend/jobs/worker.py:155-166` (`recover()`: "Call this only when no other worker uses the same database: a job that another worker is running right now would be run twice");
  `Dockerfile:54-59` (every container has its own port 8000 and the same `/data` path).
- **Failure scenario:** on a desktop a second `biohackit serve` on the same data directory normally stops on the busy port. Two containers never share a port, so that guard is void:
  an operator who starts the new version beside the old one on the same volume (a "start new, then stop old" upgrade, a second `docker run` to try something, `--scale 2`) gets two servers on one database.
  The second one queues again the job the first is running (it runs twice) and applies its migrations under the first one's code. `spec.md:19` requires handlers to be safe to run twice, and no handler is registered yet
  (`openspec/changes/x04-self-contained-runtime/tasks.md:24`; `backend/jobs/registry.py:31` has no caller outside tests), so the damage today is nil; the migration race is not covered by that rule.
- **Suggested fix:** answer Q1526 with a lock: hold an exclusive `flock` on a file in the data directory for the life of `serve` and refuse to start when it is taken (it also works between containers on one host volume).
  Say "one container per volume" in `docs/STAGING.md`.

Source: docs/audit/2026-12-27/files/c001.md

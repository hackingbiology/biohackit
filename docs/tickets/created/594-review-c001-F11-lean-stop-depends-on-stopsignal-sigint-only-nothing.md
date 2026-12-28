# [review] Clean stop depends on STOPSIGNAL SIGINT only; nothing pins the line

Labels: review
Parent: #401

Part of #401

Finding `c001-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** robustness / low. Unverified by the project: `docs/QUESTIONS.md:606` (Q1547 c).
- **Evidence:** `Dockerfile:56-59`; `cli.py:18-31` (no `signal` import; `serve` relies on `KeyboardInterrupt`, `:168-172`);
  contrast `backend/jobs/management/commands/run_jobs.py:28` (installs a SIGTERM handler); `backend/jobs/worker.py:25`, `:211-214` (stop waits up to 5 s for the running job);
  no test mentions `STOPSIGNAL` (`test_staging_container.py:250-264` checks `CMD`, `EXPOSE`, `VOLUME` only; the word appears in `tools/staging/smoke.py:191` in a docstring).
- **Failure scenario:** Python is PID 1 in the container and has a handler for SIGINT only; the kernel does not deliver to PID 1 a signal it has no handler for.
  Anything that sends SIGTERM (`docker kill -s TERM`, `kill 1` inside the container, a `stop_signal` override, a platform that ignores the image's stop signal) is ignored until SIGKILL:
  requests are cut and a running job stays `running` until the next start queues it again (`backend/jobs/worker.py:155-166`). If the `STOPSIGNAL` line is deleted, every test stays green and each `docker stop` takes the full grace period.
  Also: the worst-case clean stop is the server's own drain time plus the 5 s job wait, which is close to Docker's default 10 s grace (not measured).
- **Suggested fix:** handle SIGTERM in `serve` the way `run_jobs` does (turn it into the same shutdown path) and keep `STOPSIGNAL SIGINT`; add `("STOPSIGNAL", "SIGINT") in final` to the file test;
  set `stop_grace_period` in the compose file if jobs become long.

Source: docs/audit/2026-12-27/files/c001.md

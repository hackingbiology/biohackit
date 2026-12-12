# [review] Residual medium findings on x04-d2-in-process-jobs-table-worker

Labels: autodev

[
 {
  "file": "backend/jobs/worker.py",
  "line": 84,
  "severity": "medium",
  "claim": "An outcome whose write fails with a non-transient DatabaseError stays at the head of `_unsaved` for ever, and because `run_one` calls `store_unsaved()` before `claim`, a long-running worker (the `serve` thread or `manage.py run_jobs` without `--once`) runs no further job until the process is restarted.",
  "fix": "In `_store`, keep an outcome for a later write only on transient errors (`OperationalError`/`InterfaceError`). For any other `DatabaseError`, or after N failed writes of the same outcome, write a sanitised outcome (`status=failed`, `last_error` = a fixed text plus the error type) and remove the entry. Strip `\\x00` from the error text in `_failure`. Add a test where the write of one job's outcome always raises `DataError` and the next job still runs.",
  "confirmed": true,
  "reason": "Confirmed by reading the code; nothing was executed, and the concrete trigger is unverified. backend/jobs/worker.py:69-76: `_store` appends the outcome to `_unsaved` on any `DatabaseError`, which includes deterministic subclasses such as `DataError`. worker.py:79-85: `store_unsaved` retries `_unsaved[0]` with no attempt bound and no drop path, and a raise leaves the entry in place. worker.py:130-131: `run_one` calls `store_unsaved()` before `claim`, so a write that always fails means no job is claimed again. worker.py:176-181: `_poll` only logs the error, so the thread stays alive but idle. worker.py:91: `last_error` is handler-controlled text, cut to length but not sanitised, so the same write repeats unchanged. backend/tests/test_jobs.py:354-369 pins this blocking for a transient 'database is locked' only; no test covers an error that never clears. backend/jobs/management/commands/run_jobs.py: without `--once` the command runs `run_until` in one process, so the block also applies on the hosted path; with `--once` the process exits and the job is left in `running` instead. Unverified: that a NUL character in the error text makes psycopg 3 (backend/pyproject.toml:14, `psycopg[binary]>=3.1`) raise `DataError` on PostgreSQL. My check against the database needed approval, and the installed psycopg source is outside the allowed directory. I found no deterministic trigger on the default SQLite runtime: `last_error` is a `TextField` (backend/jobs/models.py:39), so there is no length limit to exceed. Medium is the ceiling: the unbounded head-of-line retry for non-transient errors is real, but the practical trigger rests on the PostgreSQL path."
 }
]

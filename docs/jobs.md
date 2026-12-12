# Background jobs (x04 d2)

Spec: `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md`, requirement "Background jobs run inside the process from a jobs table". Code: `backend/jobs`. Tests: `backend/tests/test_jobs.py`, `test_jobs_serve.py`, `test_jobs_race.py`.

Background work is a row in the table `jobs_job` of the application database. There is no broker, no queue library and no extra service (Q730, Q110).

## Who runs the jobs

- `biohackit serve` starts one worker thread in its own process, once it listens on its address. It first queues again the jobs that an earlier stop left running. A start that fails because the port is taken touches no job. `biohackit serve --no-jobs` starts no worker.
- `manage.py run_jobs` runs the same worker as a command of its own, for an instance that does not use `biohackit serve` or that starts it with `--no-jobs`. `--once` runs the jobs that are due now and exits. `--recover` first queues again the jobs left running; use it only when no other worker runs on the same database (Q1526). Ctrl+C cuts the running job short: the job is queued again (or marked failed when it has no attempt left) before the command exits, so a plain restart runs it again. A termination signal (SIGTERM) lets the running job finish, then the command exits. Only a kill that the command cannot catch leaves a job `running` until `--recover` or a start of `biohackit serve` (Q1529).

## Add a kind of job

Register the handler when the app is loaded (`AppConfig.ready`), so that every process knows it, then enqueue:

```python
from jobs import registry

def rebuild_index(payload):  # payload: the JSON stored with the job
    ...

registry.register("terminology.rebuild_index", rebuild_index)
registry.enqueue("terminology.rebuild_index", {"release": 12})
```

`enqueue` refuses a kind without a handler (`UnknownJobKindError`). `run_after=<datetime>` delays a job.

Rules for a handler:

- It must be safe to run more than once. A stop of the process can interrupt it at any point, and it then runs again (Q1525).
- Keep the payload small: identifiers, not the data itself (Q1527).
- The worker does not open a database transaction around the handler; open one where the handler needs it.
- Raise an error to report a failure. The worker stores the error type and message on the job and logs the traceback.
- Do not call `sys.exit`. A handler that raises `SystemExit` has failed like any other: the attempt is stored as failed and neither the worker nor the process exits. Nothing a handler raises ends the worker thread of `biohackit serve`; the error is logged and the thread goes on.

## Life of a job

| status | meaning |
|---|---|
| `queued` | waits for the worker; not run before `run_after` |
| `running` | claimed by one worker (`attempts` was increased) |
| `done` | the handler returned |
| `failed` | every attempt failed; `last_error` holds the last error text |

A failed attempt queues the job again after `RETRY_DELAY` until `max_attempts` is reached. The defaults (5 seconds between polls, 3 attempts, 1 minute before a retry, finished jobs kept) are constants in `backend/jobs/worker.py` and `backend/jobs/models.py`; they are open questions Q1520–Q1524.

A job is claimed with one conditional `UPDATE` (`status = 'queued'` in the filter), so two workers never run the same queued job. This uses only the Django ORM and works the same on SQLite and PostgreSQL.

When the database refuses the write of an outcome (for example "database is locked"), the worker keeps the outcome in memory and writes it before it claims the next job, so a finished job does not stay `running` and its handler does not run again. An outcome is written only while the same attempt still owns the row (`status = 'running'` and the same `attempts`).

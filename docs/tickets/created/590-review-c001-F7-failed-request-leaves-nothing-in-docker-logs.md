# [review] A failed request leaves nothing in docker logs

Labels: review
Parent: #401

Part of #401

Finding `c001-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** robustness (error handling that hides failures) / medium. The root cause is in `settings.py` and `cli.py`; it is listed here because the log is the only diagnostic channel of the image.
- **Evidence:** `Dockerfile:44` (`PYTHONUNBUFFERED=1`, so output is meant to be read) and `:59`; `settings.py:23` (`DEBUG` false by default) and the whole file (294 lines): no `LOGGING`, no `ADMINS`;
  `cli.py:116-122` (the server is started with `create_server(...)` / `server.run()`; no logging is configured in `cli.py`, imports at `:18-31`);
  `docs/STAGING.md:28-34` (operators are told to read the container log).
  Django's default logging sends the `django` loggers to the console only when `DEBUG` is true and otherwise to the `ADMINS` mail handler
  (checked in the installed Django 5.2.20 under `backend/.venv`, `django/utils/log.py`; not a repository file).
  `backend/jobs/worker.py:137`, `:179-185` (job errors do reach stderr, but only through Python's last-resort handler: no time, no level).
- **Failure scenario:** a request ends in "Server Error (500)" inside the container — for example the first fault that exists only in the image (F1) or a permission problem on `/data` (F4).
  The browser shows the plain error page and `docker logs` shows nothing: no traceback, no request line. The same holds for the "Bad Request (400)" of a host name missing from `ALLOWED_HOSTS` (F16):
  Django's explanation is logged to `django.security.DisallowedHost` and dropped. The only way left to see the cause is to start the instance with `DEBUG=true` on its published port.
- **Suggested fix:** add a `LOGGING` setting with one stream handler (stderr, time and level in the format) for the root logger and for `django`, `django.request`, `django.security` at WARNING or INFO;
  or configure it in `cli.serve` before the server starts. Consider one access-log line per request. Add a test: with `DEBUG` false, a view that raises writes its traceback to stderr.

Source: docs/audit/2026-12-27/files/c001.md

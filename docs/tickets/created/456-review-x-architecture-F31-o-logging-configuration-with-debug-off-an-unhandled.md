# [review] No logging configuration: with debug off, an unhandled request error is written nowhere

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F31` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/biohackit/settings.py` defines neither `LOGGING` nor `ADMINS`; `DEBUG`
  defaults to false (`backend/biohackit/settings.py:23`, `:35`) and staging sets it to false
  (`docker-compose.staging.yml:18`). By reading the installed Django defaults
  (`backend/.venv/lib/python3.12/site-packages/django/utils/log.py:18-66`): with debug off the
  console handler is filtered
  out and errors of the `django` loggers go only to the handler that e-mails `ADMINS`. The job
  worker logs through its own logger (`backend/jobs/worker.py:29`, `:137`), which has no handler
  configured; Python then prints errors to standard error, unformatted and without a time. Not
  executed.
- Why it matters: "fails loudly" is a product principle (`openspec/project.md:26`). The twelve
  known `500` answers of F12, and any new one, leave no trace for the operator of a staging site
  or of a desktop install; the same holds for a failing background job once jobs exist.
- Suggested fix: one logging configuration (console in every mode, a rotating file in the data
  directory, a request id in each line), set by `biohackit serve` and by the settings module.

Source: docs/audit/2026-12-27/cross/architecture.md

# [review] The guard runs inside AppConfig.ready()

Labels: review
Parent: #401

Part of #401

Finding `c003-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness · Severity: low
- Evidence: `backend/accounts/apps.py:9-13`; `backend/accounts/demo.py:16`;
  `django/db/backends/utils.py:24-28`, `:94-98`; `backend/biohackit/cli.py:157`, `:183-198`.
- Why it matters:
  - Django 5.2 warns on every demo-mode start ("Accessing the database during app initialization
    is discouraged") and the start fails outright when warnings are errors.
  - It runs for every management command. With demo mode on in the environment, a test run
    queries the configured database, not the test database; with one non-demo user it also stops
    the commands an operator needs to look at the problem (`shell`, `dbshell`, `dumpdata`) until
    demo mode is turned off.
  - The refusal reaches the person who typed `biohackit serve` as a Python traceback, while the
    same command prints one plain sentence for a busy port or a missing package.
  - The connection opened by the query stays open in the importing process (relevant to a
    pre-fork server started with preload).
- Fix: keep one function; call it from the entry points that serve (`cli.serve` after migrate,
  `wsgi.py`, `asgi.py`) and from `post_migrate` (see F1); in `cli.serve` catch
  `ImproperlyConfigured`, print the sentence and return 1; close the connection after the check.

Source: docs/audit/2026-12-27/files/c003.md

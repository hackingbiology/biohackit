# [review] No way to run management commands with the generated key; the biohackit command is absent

Labels: review
Parent: #401

Part of #401

Finding `c001-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** gap / medium. Known in part: `docs/QUESTIONS.md:588` (Q1422), `:592` (Q1426).
- **Evidence:** `settings.py:34` (`SECRET_KEY = env("SECRET_KEY")`, no default); `cli.py:91-92` with `:156` (the generated key is put only into the environment of the `serve` process);
  `Dockerfile:59` (the only entry point); `backend/pyproject.toml:21-22` with no `[build-system]`, and `backend/uv.lock:17` (`source = { virtual = "." }`): the console script is not installed;
  `cli.py:194-196` (the port message tells the reader to run `biohackit serve --port ...`); `spec.md:38` ("runs `biohackit serve`").
- **Failure scenario:** a container started with the default `CMD` and no `SECRET_KEY` (the case `spec.md:10-12` describes).
  `docker exec <container> python manage.py createsuperuser` — or `import_loinc`, `seed_reference`, `load_demo`, `run_jobs` (`spec.md:19` names `manage.py run_jobs` for hosted instances) —
  stops with "Set the SECRET_KEY environment variable". The natural reaction, recreating the container with `-e SECRET_KEY=<new value>`, makes the configured key win over `/data/secret_key` (`cli.py:91`):
  every session and signed token is invalid from then on. `docker run <image> biohackit serve` fails with "executable file not found",
  and `python -m biohackit.cli` works only with `/app/backend` as working directory, because the project is not installed.
  The admin site is routed by default (`backend/biohackit/urls.py:21-22`), yet the image offers no documented way to create its first user that works with the default start
  (a throw-away `-e SECRET_KEY=...` on `docker exec` works for commands that sign nothing; an operator should not have to know that).
- **Suggested fix:** one of: (a) `settings.py` reads `<data dir>/secret_key` when the variable is unset and the file exists (the alternative Q1422 asks about);
  (b) a `biohackit manage <command> ...` sub-command that calls `prepare_environment` and then Django's command runner.
  In the image: a two-line `/usr/local/bin/biohackit` shim (`exec python -m biohackit.cli "$@"`) or a build system so the entry point is installed (task e1),
  and consider `ENTRYPOINT ["python","-m","biohackit.cli"]` + `CMD ["serve", ...]` so that `docker run <image> serve --no-jobs` works.
  The staging compose file repeats the whole command only because it must run two commands first (`docker-compose.staging.yml:12-15`); it would then set `entrypoint:`.

Source: docs/audit/2026-12-27/files/c001.md

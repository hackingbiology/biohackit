# [review] Two runtime topologies remain in the repository; packaging assumes the repository layout

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F25` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: the local stack still starts a TimescaleDB image, a development server and a Node
  server (`docker-compose.yml:3`, `:25`), and the frontend keeps a server configuration with
  rewrites (`frontend/next.config.ts:10-36`), against the single-process principle
  (`docs/ROADMAP.md:20-21`). `CORS_ALLOWED_ORIGINS` is read (`backend/biohackit/settings.py:25`)
  and set in both compose files, but no CORS middleware is installed
  (`backend/biohackit/settings.py:76-88`). The PostgreSQL driver and a second WSGI server are
  mandatory dependencies of a runtime that defaults to SQLite and waitress
  (`backend/pyproject.toml:14-18`). The demo loader imports a script from `tools/`
  (`backend/demo/load.py:83`), which the image does not contain (`.dockerignore:3-5`). The backend
  packages have generic top-level names (`core`, `jobs`, `demo`, `tests`) and no build
  configuration, which the planned single package has to solve
  (`openspec/changes/x04-self-contained-runtime/tasks.md`, task e1).
- Why it matters: two stacks double the surface to keep working, and the configuration that is
  read but has no effect misleads whoever deploys.
- Suggested fix: remove or clearly label the legacy stack; move the dataset check into the
  backend package; put the apps under one package name before the wheel is built, keeping the
  app labels.

Source: docs/audit/2026-12-27/cross/architecture.md

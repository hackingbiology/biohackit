# [review] The default command installs packages again at every container start

Labels: review
Parent: #401

Part of #401

Finding `c002-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness
- Severity: medium (latent: today the only caller replaces the command, `docker-compose.yml:23-25`)
- Evidence:
  - `backend/Dockerfile:14` — build: `uv sync --frozen --no-dev`.
  - `backend/Dockerfile:21` — start: `uv run` with no `--frozen`, `--no-dev` or `--no-sync`.
  - `backend/pyproject.toml:33-40`, `backend/uv.lock:39-46` — the `dev` group: pytest,
    pytest-django, ruff, factory-boy, coverage.
  - `docs/tickets/created/48-1795550287--review-blocking-findings-left-on-m00c-t.md:13` — the earlier
    staging command was `uv run --frozen --no-dev …`, so the need for the flags was known.
  - `backend/tests/test_lockfile_sync.py:29-37` — the lock test compares package names only.
- Failure scenario (expected, documented behaviour of `uv run`: it checks the lock and brings the
  project environment up to date before it runs the command, and the default groups include `dev`):
  `docker run -e SECRET_KEY=… <image>`.
  1. Every new container downloads and installs the dev packages that the build left out on purpose.
  2. With no network the container does not start. x04 requires that the application runs offline
     (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:114-119`).
  3. What runs is not what was built. If `pyproject.toml` raises a version bound and the lock is not
     refreshed, the name-only test passes, the `--frozen` build passes, and the start resolves again
     and installs other versions.
  4. With the bind mount of `docker-compose.yml:32-33`, uv works on the host folder as root: it
     creates `backend/.venv`, or replaces an existing one whose interpreter path does not exist in
     the container, and can rewrite `backend/uv.lock`. In the reviewed checkout the host environment
     links to `/usr/bin/python3` (`backend/.venv/pyvenv.cfg`, a local file that is not in git), a path
     the slim base image is not expected to have. `backend/.venv` is shared by every development lane
     (`docs/ecosystem/x04-wsgi-server.md:28`).
- Suggested fix: do not start through `uv run`. Put the environment on PATH and run `python`, as the
  root image does (`Dockerfile:43,59`); at the least use `uv run --no-sync`. Build with
  `uv sync --locked` instead of `--frozen`, so that a stale lock stops the build (after uv is pinned,
  c002-F5).

Source: docs/audit/2026-12-27/files/c002.md

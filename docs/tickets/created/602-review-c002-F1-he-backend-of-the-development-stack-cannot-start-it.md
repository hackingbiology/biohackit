# [review] The backend of the development stack cannot start: its packages are not on PATH and the bind mount hides them

Labels: review
Parent: #401

Part of #401

Finding `c002-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug
- Severity: high (limited to the development stack)
- Evidence:
  - `backend/Dockerfile:10,14` — `uv sync` runs in `/app` and creates the environment `/app/.venv`.
    The file has no `ENV PATH` line and no `UV_PROJECT_ENVIRONMENT`.
  - `backend/Dockerfile:21` — only the image `CMD` goes through `uv run`.
  - `docker-compose.yml:23-25` — the service replaces that command with
    `sh -c "python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000"`: plain
    `python`.
  - `docker-compose.yml:32-33` — `./backend:/app` mounts the host folder over `/app`, so the
    `/app/.venv` that the image holds is not visible in the container either.
  - `backend/manage.py:13-20` — what happens when Django cannot be imported.
  - Contrast: the root image puts its environment on PATH (`Dockerfile:43`). That is why the same
    `python manage.py migrate` works in `docker-compose.staging.yml:13`.
- Failure scenario (expected): fresh clone, then `docker compose up` or `make dev`. The image builds.
  The backend container runs `python manage.py migrate`. `python` is the interpreter of the base
  image, which has no Django. `manage.py` raises "Couldn't import Django…" and the container exits
  with code 1. The frontend container starts anyway (`docker-compose.yml:51-52` waits for the start
  of the backend, not for its health), so `http://localhost:3000` loads and every call to the API
  fails. The scenario "Fresh-clone dev start"
  (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:14-18`) and acceptance
  point 1 of m00 (`openspec/changes/m00-foundations/proposal.md:64`) are not met.
- Why it matters beyond the scenario: `make dev` (`Makefile:53-54`) is the only start of the whole
  stack that the repository offers a new contributor; the setup guide is still an open task
  (`openspec/changes/x04-self-contained-runtime/tasks.md:31`).
- Confidence: high. It rests on three documented behaviours: `uv sync` installs into the `.venv` of
  the project and not into the base interpreter; a compose `command:` replaces the image `CMD`; a
  bind mount hides what the image has at that path.
- Do not repair it by writing `uv run …` in the compose command: see c002-F2, last point.
- Suggested fix, if the three-service stack stays until x04 e2 part 2: keep the environment outside
  the mounted folder, put it on PATH, and start Python directly (sketch, not built):

  ```dockerfile
  ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
      PATH="/opt/venv/bin:$PATH" \
      PYTHONUNBUFFERED=1 \
      PYTHONDONTWRITEBYTECODE=1
  WORKDIR /app
  COPY pyproject.toml uv.lock ./
  RUN uv sync --frozen --no-dev
  COPY . .
  CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
  ```

  Otherwise do part 2 now and delete this file (c002-F3).

Source: docs/audit/2026-12-27/files/c002.md

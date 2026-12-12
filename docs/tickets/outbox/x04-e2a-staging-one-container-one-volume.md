# [X04] e2 part 1: staging runs as one container with one volume
Labels: autodev, feature
Milestone: X04
Parent:

## Goal
Staging stops running three services (TimescaleDB, gunicorn, Next.js server). One image, built by the `Dockerfile` at the repository root, holds the static user interface and runs `biohackit serve` on SQLite; all data is in `/data` on one named volume; only port 18800 is published.

## Spec
`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md`, requirement "One container, one volume":
- `self-contained-runtime::staging-compose-has-one-service-and-one-volume`
- `self-contained-runtime::container-start-needs-only-secret-key`

## Acceptance
- `docker-compose.staging.yml` has exactly one service and one named volume, publishes only `18800:8000`, and names no `DATABASE_URL` and no database server.
- `SECRET_KEY` is the only variable without a default.
- Every path the root `Dockerfile` copies is in git and inside the build context (`.dockerignore`).
- `backend/tests/test_staging_container.py` covers the two scenarios; `python3 tools/portability/check.py --base origin/main` passes.
- `tools/staging/smoke.py` (no Docker) builds the export, serves it and gets 200 for `/` and `/api/public/protocols/`.
- Not checked here (no Docker in the lane): the image build and the container start; see Q1547 in `docs/QUESTIONS.md`.

## Not in this ticket (part 2)
Dev `docker-compose.yml`, removal of `backend/Dockerfile` and `frontend/Dockerfile`, demo mode on staging (x05 b3b).

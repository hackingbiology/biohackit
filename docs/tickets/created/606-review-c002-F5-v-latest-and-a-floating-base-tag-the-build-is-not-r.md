# [review] uv:latest and a floating base tag: the build is not reproducible and uses a uv that CI never runs

Labels: review
Parent: #401

Part of #401

Finding `c002-F5` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness
- Severity: low for this file (the root `Dockerfile:30,32` has the same two lines and feeds staging)
- Evidence:
  - `backend/Dockerfile:8` — `ghcr.io/astral-sh/uv:latest`; `backend/Dockerfile:5` —
    `python:3.12-slim` (patch release and operating-system release float).
  - `.github/workflows/ci.yml:24,77` — CI pins uv to `0.4.x`. `Makefile:4` — the host uses whatever
    `python3 -m uv` is installed; in the reviewed checkout the host environment was created by uv
    0.13.7 (`backend/.venv/pyvenv.cfg`, a local file that is not in git). `backend/uv.lock:1-2` — the
    lock is at `version = 1`, `revision = 5`. Nothing ties the uv that writes the lock, the uv of CI
    and the uv of the image to one version.
  - m00 requires reproducible versions
    (`openspec/changes/m00-foundations/specs/foundations-architecture/spec.md:43-45`), and the project
    pins its other tools exactly (`openspec/changes/m00c-autodev-v2/tasks.md:11,19`).
- Failure scenario: a uv release changes a default or a lock rule. The next
  `docker compose up --build` takes it. CI stays green because it runs another uv, so the break
  shows only on a developer's machine. The same image built on two days can differ with no change in
  the repository.
- Suggested fix: pin uv to the exact version that writes the lock, in the Dockerfiles, in CI and in
  the Makefile, and keep the three equal with a file test. Pin the base image to a patch version or
  a digest.

Source: docs/audit/2026-12-27/files/c002.md

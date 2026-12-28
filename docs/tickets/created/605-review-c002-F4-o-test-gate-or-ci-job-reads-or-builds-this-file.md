# [review] No test, gate or CI job reads or builds this file

Labels: review
Parent: #401

Part of #401

Finding `c002-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: test
- Severity: medium
- Evidence:
  - `backend/tests/test_staging_container.py:31-34` and `backend/tests/test_staging.py:15-16` — the
    file tests read the root `Dockerfile`, the root `.dockerignore` and the staging compose file
    only. The build-context test (`test_staging_container.py:365-378`) covers the root context only.
  - `.github/workflows/ci.yml:9,47,95,129,162` — five jobs, none builds an image or reads a compose
    file except through the portability gate.
  - `tools/portability/check.py:189-200` with `tools/portability/compose_services.json:2` — the only
    automated check of `docker-compose.yml` is the list of service names.
  - `tools/semgrep/semgrep_gate.py:23-24` — the static-analysis gate runs Django and TypeScript
    rules; no Dockerfile rules.
  - `docs/TRACEABILITY.md:447-448` — `foundations-architecture::fresh-clone-dev-start` and
    `stack-pinned-in-lockfiles` have no test.
  - `docs/AUTODEV-LOG.md:6` — when the development stack was written, "docker compose up" was "not
    run on runner".
  - `docs/QUESTIONS.md:606` (Q1547) and `docs/STAGING.md:110-112` — image builds are verified only by
    a real staging deploy, and since x04 e2 part 1 that deploy does not use this file. (Before it,
    the staging stack built this file and started it with `uv run --frozen --no-dev gunicorn …`,
    `docs/tickets/created/48-1795550287--review-blocking-findings-left-on-m00c-t.md:13`; the build
    lines may have been exercised that way, the `CMD` and the development command were not.)
- Why it matters: c002-F1 makes the only use of the file fail, and nothing in the repository can
  notice. The `CMD` line (`backend/Dockerfile:21`) is never executed by anything in the repository.
- Suggested fix: if the file stays, add file tests in the style of `test_staging_container.py`
  (standard library only, no Docker, no extra CI load): the interpreter named in the compose
  `command:` is on the PATH the image sets; the environment is not under a path that compose mounts;
  `backend/.dockerignore` leaves out the same local files as the root one (reuse
  `_in_build_context`). If the file goes (c002-F3), add one test that the legacy files are gone and
  that `docker-compose.yml` builds from the root `Dockerfile`.

Source: docs/audit/2026-12-27/files/c002.md

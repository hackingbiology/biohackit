# [review] The build that is deployed is never built in CI

Labels: review
Parent: #401

Part of #401

Finding `c000-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: medium
- Evidence: `.github/workflows/ci.yml:95-127` (lint, tsc, jest; no build). The only build happens inside the mobile gate (`tools/mobile/mobile_gate.py:219-224`) with the default configuration, which is `output: "standalone"` (`frontend/next.config.ts:48-49`; `tools/mobile/mobile_gate.py:180-190` does not set `BIOHACKIT_STATIC_EXPORT`). Staging is built from the root `Dockerfile` with `BIOHACKIT_STATIC_EXPORT=1` (`Dockerfile:22-27`) and `uv sync --frozen --no-dev` (`Dockerfile:38`). `tools/staging/smoke.py` builds and serves the export, but it is run by hand (`docs/STAGING.md:93-96`) and is in neither `ci.yml` nor `gates.sh`.
- Failure scenario: a page uses something a static export rejects (a route handler, a dynamic route without static parameters, request headers), or backend code imports a package that only the dev group installs. Lint, tsc, jest and the standalone build pass; the staging rebuild fails or the container does not start; nothing in CI shows it. The scenarios "Every route works from the static build" and "Container start needs only SECRET_KEY" (`openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:95`, `:44`) are covered only by tests that read the files.
- Suggested fix: a CI job that runs `tools/staging/smoke.py` (the runner has Node 20 or newer) or builds the image; x04 e1 already plans "a clean-machine smoke test in CI" (`openspec/changes/x04-self-contained-runtime/tasks.md:28`).

Source: docs/audit/2026-12-27/files/c000.md

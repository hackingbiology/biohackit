# [review] Image and static export are never built or started by an automated check

Labels: review
Parent: #401

Part of #401

Finding `c001-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** test / medium. Known in part (Q1547).
- **Evidence:** `test_staging_container.py:4-6` ("Docker is not available where these tests run ... no container is built or started");
  `tools/staging/smoke.py:13` ("the image itself stays unchecked"); `docs/STAGING.md:110-112`; `docs/QUESTIONS.md:606` (Q1547 a-e, still open);
  `.github/workflows/ci.yml:95-127` (frontend job: lint, tsc, jest; no `next build`), `:129-160` (mobile gate);
  `tools/mobile/mobile_gate.py:223` and `frontend/playwright.config.ts:29` (the gate builds the standalone variant and serves it with `next start`);
  `BIOHACKIT_STATIC_EXPORT` is set only in `Dockerfile:22` and `tools/staging/smoke.py:45`.
- **Why it matters:** every guarantee about this file is a guarantee about its text. The first real build is the staging deploy
  (`docs/STAGING.md:16`). If that build fails, `docker compose up -d --build` stops before it replaces the container, so staging keeps
  serving the previous image; the only signal is the deploy log that the planner reads afterwards (`tools/autodev2/prompts/planner.md:6`).
  Second effect: the accessibility and mobile gate (WCAG 2.2 AA) checks the standalone build, while the image ships the static export served by Django
  (`backend/biohackit/frontend_views.py`); a regression that exists only in the exported variant (the pre-rendered shells of the dynamic routes, the 404 fallback) is not gated.
- **Suggested fix:** keep it cheap for CI and for the shared server: (1) a static Dockerfile check in the gates (`docker build --check` or hadolint: no image is built);
  (2) one image job limited by path filter to `Dockerfile`, `.dockerignore`, the two lockfiles and `frontend/next.config.ts` (or nightly): build, start with a
  temporary volume, request `/`, `/api/public/protocols/` and one `/static/admin/...` file, then `docker stop` and assert exit code 0 within the grace period;
  (3) answer Q1547 with the log of the first real deploy; (4) run the mobile gate against the export at least once per release.

Source: docs/audit/2026-12-27/files/c001.md

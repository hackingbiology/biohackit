# [review] What ships is never built or exercised by a gate

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium (High once people install the package or use an instance with real data)

**Evidence**

- What ships: the static export (`Dockerfile:22-27`, `BIOHACKIT_STATIC_EXPORT=1`), served by Django (`backend/biohackit/frontend_views.py`), in one image (`Dockerfile:30-59`).
- The browser gates build the other configuration. `tools/mobile/mobile_gate.py:180-190` does not set `BIOHACKIT_STATIC_EXPORT`, so `next build` (`:223`) produces the standalone server build (`frontend/next.config.ts:48-49`), and Playwright starts `next start` (`frontend/playwright.config.ts:29`). The e2e specs and every axe check run against a Node.js server that x04 removed from the product (`docs/ROADMAP.md:21`).
- The frontend CI job does not build at all (`ci.yml:117-127`).
- `tools/staging/smoke.py` builds the export and serves it with `biohackit serve`. No gate and no CI job calls it: `gates.sh` and `ci.yml` do not name it, and `docs/STAGING.md:93-97` gives it as a manual command. It "does not build or start a container" (`tools/staging/smoke.py:13`).
- `docs/STAGING.md:110-112`: "the image build and the container start are checked only by a real deploy (Q1547)". `docs/QUESTIONS.md:606` lists what was never verified because the lane cannot run Docker.
- A defect of this class already happened. `docs/QUESTIONS.md:844` (Q1873): links to `/protocols/<id>` answered 404 on the single-process runtime, while "the Next dev server and the mobile gate are not affected".
- Planned and open: `openspec/changes/x04-self-contained-runtime/tasks.md:28` ("a clean-machine smoke test in CI").

**Why it matters**

- Failures that only the export has are found on the public staging host after the merge: a dynamic route without static parameters, a feature that `output: "export"` does not support, the Django fallback for deep links, cache headers, the scope of the service worker.
- The same holds for the image: base images, uv, `collectstatic`.
- The planner has a "fix-staging" priority (`tools/autodev2/prompts/planner.md:6`). Detection is by breaking staging.

**Suggested fix**

1. Run the mobile gate and the e2e specs on the export: build with `BIOHACKIT_STATIC_EXPORT=1` and serve `out/` with `biohackit serve`. `smoke.py` already holds these steps. The API can still be answered in the browser as today.
2. Add `smoke.py` to `gates.sh` and to CI, with one deep link per dynamic route.
3. Add a CI job that builds the root `Dockerfile` and starts the container once. GitHub runners have Docker. This answers Q1547 (a) to (d).

Source: docs/audit/2026-12-27/cross/ci-gates.md

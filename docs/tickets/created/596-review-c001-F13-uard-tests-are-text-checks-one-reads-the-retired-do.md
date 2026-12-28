# [review] Guard tests are text checks; one reads the retired Dockerfile

Labels: review
Parent: #401

Part of #401

Finding `c001-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** test / low.
- **Evidence and effect:**
  1. `frontend/src/__tests__/pnpm-build-policy.test.ts:44-59` ("copies package.json, the lockfile and any pnpm config into the deps stage") reads `frontend/Dockerfile` (stage `deps`), the per-service file that staging no longer builds.
     `docs/STAGING.md:128-130` tells maintainers to copy a future `pnpm-workspace.yaml` "in the `frontend` stage of the root `Dockerfile`", but `Dockerfile:18` copies exactly two files and no test looks at it.
     On a pnpm bump the guard is satisfied by editing the old file, and the root build then installs without the policy file (install error or frozen-lockfile mismatch at deploy time).
  2. `test_staging.py:39`, `:52-53` are substring checks on the whole file; a commented-out line passes. `test_staging_container.py` already parses instructions (`:108-113`) and could carry these.
  3. `test_staging_container.py:324-325` checks the `??` fallback in `frontend/src/lib/api.ts` only; 11 more modules repeat the same line (for example `frontend/src/lib/labs.ts:11`, `frontend/src/lib/allauth.ts:9`, `frontend/src/lib/protocols.ts:12`).
     A `||` in any of them would send the visitor's browser to `http://localhost:8000`; only the manual smoke's scan of the built files (`tools/staging/smoke.py:114-118`) would notice.
  4. Pinned by tests although wrong or dead: `test_staging_container.py:198` (F3), `:270` (F9). Not pinned although load-bearing: `STOPSIGNAL` (F11), the user the process runs as (F4).
  5. `test_staging_container.py:328` forbids any `ARG`; this is a design choice worth a comment in the Dockerfile itself, otherwise the next person adds one for a version label and meets a failing test with no explanation in the file.
  6. `test_staging_container.py:269` unpacks exactly two stages (`build, final = _stages()`): a third stage (for example a builder stage that keeps uv out of the final image, F14) fails the test with an unpacking error instead of a statement about what is required.
- **Suggested fix:** point the jest guard at `../Dockerfile`, stage `frontend` (or move it to the pytest file tests and delete the jest one when `frontend/Dockerfile` goes);
  fold `test_staging.py:39-58` into the instruction-level tests; check the fallback with a glob over `frontend/src/lib/*.ts` (or, better, export one `API_URL` from `api.ts` and import it elsewhere).

Source: docs/audit/2026-12-27/files/c001.md

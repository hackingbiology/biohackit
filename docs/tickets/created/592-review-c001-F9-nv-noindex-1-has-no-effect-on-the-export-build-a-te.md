# [review] ENV NOINDEX=1 has no effect on the export build; a test pins it

Labels: review
Parent: #401

Part of #401

Finding `c001-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** maintainability (dead setting) / low.
- **Evidence:** `Dockerfile:23`; `frontend/next.config.ts:27-35` (the only reader of `process.env.NOINDEX` is `headers()` of the standalone configuration) versus `:38-46` (the export configuration has no headers) and `:48-49`;
  no other reader under `frontend/src`; the header that staging relies on comes from Django at run time: `backend/core/middleware.py:16-20`, `settings.py:27`, `:39`, set by `docker-compose.staging.yml:19`;
  `test_staging_container.py:270` asserts the dead value; `tools/staging/smoke.py:45` copies it.
- **Failure scenario:** the file reads as if the image were built "not indexable". A container started from it without the run-time variable (the default `CMD`, or a future demo compose file that forgets it)
  sends no `X-Robots-Tag`, and three places (Dockerfile, test, smoke) agree that everything is fine.
- **Suggested fix:** delete `Dockerfile:23`, the assertion at `test_staging_container.py:270` and the `NOINDEX` entry of `smoke.BUILD_ENV`, and add one comment: "noindex is a run-time setting of the server".
  If the image itself should default to noindex, set `ENV NOINDEX=true` in the final stage instead and let hosted production opt out.

Source: docs/audit/2026-12-27/files/c001.md

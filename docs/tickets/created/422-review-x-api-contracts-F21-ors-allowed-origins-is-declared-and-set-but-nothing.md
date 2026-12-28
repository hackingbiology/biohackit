# [review] CORS_ALLOWED_ORIGINS is declared and set but nothing reads it

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F21` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: `backend/biohackit/settings.py:25` declares it and `docker-compose.staging.yml:26` sets
  it, but no CORS package is installed or configured (`backend/biohackit/settings.py:49-88`,
  `backend/pyproject.toml:9-19`). Twelve frontend files fall back to `http://localhost:8000` when
  `NEXT_PUBLIC_API_URL` is unset (for example `frontend/src/lib/labs.ts:11`), which is another
  origin for a development page.
- Why it matters: it suggests a cross-origin deployment works; by reading, a browser would block
  the credentialed calls. The supported setups are same-origin (`Dockerfile`, `frontend/next.config.ts`).
- Suggested fix: remove the setting and the fallback (default to the same origin), or add the
  middleware and a test.

Source: docs/audit/2026-12-27/cross/api-contracts.md

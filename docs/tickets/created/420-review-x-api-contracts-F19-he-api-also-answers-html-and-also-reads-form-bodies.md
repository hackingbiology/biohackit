# [review] The API also answers HTML and also reads form bodies, which no contract says

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F19` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: `backend/biohackit/settings.py:242-268` sets neither renderers nor parsers, so the
  framework defaults apply (`rest_framework/settings.py:31-34`: JSON and the browsable HTML
  renderer; JSON, form and multipart parsers). A browser navigation to an `/api/` address gets an
  HTML page, also where `BIOHACKIT_HIDE_SERVER_PAGES` hides the other server pages
  (`backend/biohackit/settings.py:165-167`). An unknown `/api/` path and an id that is not digits get
  the site's HTML 404 (`backend/biohackit/urls.py:18`; described at
  `openspec/contracts/m02/api.json:483`), and an unhandled error an HTML 500.
- Why it matters: clients must be ready for three content types on error; the "JSON only" reading
  of the contracts is not enforced.
- Suggested fix: set `DEFAULT_RENDERER_CLASSES` to JSON only (keep the HTML renderer for
  `DEBUG`), set the parsers per view (JSON by default, multipart on the four import routes), and
  add JSON 404 and 500 handlers for the `/api/` prefix.

Source: docs/audit/2026-12-27/cross/api-contracts.md

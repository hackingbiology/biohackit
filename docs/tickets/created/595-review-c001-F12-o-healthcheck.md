# [review] No HEALTHCHECK

Labels: review
Parent: #401

Part of #401

Finding `c001-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** gap / low. Known: `docs/QUESTIONS.md:609` (Q1550: no health route exists).
- **Evidence:** `Dockerfile` (no `HEALTHCHECK`); `backend/biohackit/api_urls.py:13-22` (no health route); `settings.py:24` (default `ALLOWED_HOSTS` is `localhost,127.0.0.1`, so a probe must use one of them as host).
- **Why it matters:** a process that is up but not answering (database locked, failed start loop under a restart policy) looks "running" to Docker and to the deploy; the deploy cannot wait for readiness and reports success as soon as the container exists.
- **Suggested fix:** add a small `GET /api/health/` (one trivial database query, no account) and
  `HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health/', timeout=3)"` (no extra package needed in the slim image).

Source: docs/audit/2026-12-27/files/c001.md

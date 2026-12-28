# [review] backend/.dockerignore matches only at the top of the context, so bytecode caches are copied into the image

Labels: review
Parent: #401

Part of #401

Finding `c002-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: maintainability
- Severity: low
- Evidence:
  - `backend/.dockerignore:6-7` — `__pycache__/` and `*.pyc`. A `.dockerignore` pattern is matched
    against the path from the top of the context, so these two lines match only
    `backend/__pycache__` and `backend/*.pyc`. The form for every folder is `**/…`, which the root
    file uses (`.dockerignore:16-17`). The repository's own test models the rule the same way
    (`backend/tests/test_staging_container.py:136-167`, and `:373` for a nested cache file).
  - `backend/Dockerfile:17` — `COPY . .` copies what the ignore file lets through.
  - Measured in the reviewed checkout (disk usage, `.venv` left out): 28 `__pycache__` folders under
    `backend/`, none at the top, 295 `.pyc` files, about 5.9 MB, against about 3.1 MB of source
    files.
  - Also not left out here, but left out for the root image (`.dockerignore:11-12,15`):
    `staticfiles`, `.coverage.*`, `.mypy_cache`.
- Why it matters: about two thirds of what the build copies is host bytecode that the image does not
  need. Which files exist depends on what was imported on the host (107 of the 295 are test modules
  rewritten by pytest), so the layer of line 17 can change although no source changed.
- Suggested fix: `**/__pycache__`, `**/*.pyc`, `staticfiles`, `.coverage*`, `.mypy_cache`; better, an
  allow-list like the root file, checked by the same test (c002-F4).

Source: docs/audit/2026-12-27/files/c002.md

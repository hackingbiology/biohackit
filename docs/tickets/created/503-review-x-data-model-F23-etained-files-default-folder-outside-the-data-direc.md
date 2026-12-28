# [review] Retained files: default folder outside the data directory, orphan files, backup of a WAL database

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F23` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/biohackit/settings.py:291` (default `backend/private_media`) versus `backend/biohackit/cli.py:95` (the data directory, set only by `biohackit serve`); `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:52-61` (one data directory, one setting; backup is a copy of it); `backend/core/models.py:277-285` (the file is deleted after commit; a failure or a stop in between leaves it with no row); `backend/core/lab_import.py:330-339,370-384`; `backend/biohackit/dboptions.py:60` (WAL mode); `docs/STAGING.md:56-57` (backup while stopped).
- Why it matters: on an installation that relies on the defaults (no `PRIVATE_MEDIA_ROOT` in the environment; the Docker image sets it), a management command run without the CLI resolves uploads to a different folder than the server, so a deletion through it removes the row and leaves the file. Health files without a row are invisible to erasure. A copy of a WAL-mode database taken while the process runs can be inconsistent; the desktop audience will copy the folder while the app is open.
- Suggested fix: derive `PRIVATE_MEDIA_ROOT` from the data directory in `settings.py`, as the database and mail folder already are. Add a command that lists files with no row and rows with no file. Add `biohackit backup`, using SQLite's online backup, and say so in the user guide.

Source: docs/audit/2026-12-27/cross/data-model.md

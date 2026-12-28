# [review] uv:latest and floating base tags: build not reproducible, never tested with the uv CI uses

Labels: review
Parent: #401

Part of #401

Finding `c001-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **unrated**. Not yet verified; to be handled in the defect round after full implementation.

- **Kind / severity:** robustness / medium.
- **Evidence:** `Dockerfile:32` (`ghcr.io/astral-sh/uv:latest`), `Dockerfile:10` (`node:20-slim`), `Dockerfile:30` (`python:3.12-slim`);
  `.github/workflows/ci.yml:21-24` and `:74-77` (CI installs uv `0.4.x`); `backend/Dockerfile:8` (same `latest`);
  `docs/QUESTIONS.md:590` (Q1424: `backend/uv.lock` "was edited by hand ... please run `uv lock --check` once");
  `backend/terminology/search_backends/sqlite.py:106-110` (FTS5 tables with `tokenize='trigram'`; no version check anywhere in `backend/`).
- **Failure scenarios:**
  1. The tool that reads the lockfile in the image is whatever was published most recently, executed as root during the build.
     A uv release that changes `sync` defaults or lockfile handling breaks (or silently changes) the staging build on a day when the repository did not change,
     while CI stays green because it runs a different uv. Two builds of the same commit can differ.
     Three uv versions are already in play: `0.4.x` in CI, `latest` in the image, and 0.13.7 for the development environment on this server (`backend/.venv/pyvenv.cfg`, a local file, not in the repository).
  2. The Python base image brings the SQLite library. The search migration needs FTS5 with the trigram tokenizer; the current Debian-based image is expected to have it
     (not verified here), but a change of base image would fail at the first `migrate` inside the container, not at build time.
  3. Because the tags float, every build asks two registries to resolve them, so a registry outage or pull limit fails the deploy even when every layer is cached
     (reviewer's knowledge of BuildKit, not observed).
- **Suggested fix:** pin uv to one exact version in `Dockerfile` and in `ci.yml` and bump both in the same commit (optionally add the image digest).
  Once the pinned uv is the one that writes the lock, use `uv sync --locked` instead of `--frozen` (`Dockerfile:38`): the build then fails when `pyproject.toml` and the lock disagree,
  which today only a name comparison guards (`backend/tests/test_lockfile_sync.py:29-37`; a raised version range passes it and `--frozen` installs the old version).
  For the base images keep the minor tag and add a digest only if an update bot is set up (none is configured under `.github/`); otherwise digests go stale.
  Add a one-line build assertion after `uv sync`:
  `RUN python -c "import sqlite3; sqlite3.connect(':memory:').execute(\"create virtual table t using fts5(x, tokenize='trigram')\")"`.

Source: docs/audit/2026-12-27/files/c001.md

# [review] Lockfile entries written by hand, and CI does not check that the lockfile matches the manifest

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:** `docs/ecosystem/x04-wsgi-server.md:25` ("`backend/uv.lock` was edited by hand from the PyPI JSON ... because this lane may not run `uv lock`"); `docs/AUTODEV-LOG.md:18` (gunicorn entry written the same way); `.github/workflows/ci.yml:32`, `:85` and `Dockerfile:38` use `uv sync --frozen`, which installs the lockfile as it is without comparing it with `pyproject.toml`; `backend/tests/test_lockfile_sync.py:28-51` compares package names only (not version ranges, extras or the development group).
- **Why it matters:** hashes protect against a wrong file, but not against a wrong graph: a missing transitive dependency, a wrong marker, or a version outside the declared range would pass.
- **Suggested fix:** run `uv lock --check` (or `uv sync --locked`) in the CI job of F5, and let one trusted step regenerate the lockfile instead of agents typing entries.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md

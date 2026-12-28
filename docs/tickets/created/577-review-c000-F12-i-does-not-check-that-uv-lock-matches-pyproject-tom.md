# [review] CI does not check that uv.lock matches pyproject.toml, and uses another uv than the images

Labels: review
Parent: #401

Part of #401

Finding `c000-F12` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness · Severity: medium
- Evidence: `.github/workflows/ci.yml:32` and `:85` (`uv sync --frozen`: the lockfile is used as it is and not compared with `pyproject.toml`); `:35`, `:38`, `:45`, `:93` (`uv run …` without `--frozen`, `--locked` or `--no-sync`: uv re-checks the lock and may resolve again inside the runner); `:24` and `:78` (uv `0.4.x`); `backend/uv.lock:1-2` (`revision = 5` and `upload-time` fields, written by a much newer uv); `Dockerfile:32` and `backend/Dockerfile:8` (`uv:latest`); `backend/tests/test_lockfile_sync.py:29-38` (compares package names only); `.gitignore:24` ("keep uv.lock committed for reproducible CI").
- Evidence in the repository that the lockfile needs a mechanical check: it was edited by hand (`docs/QUESTIONS.md:698`, which ends with "please run `uv lock --check` and `uv sync` once"; `docs/AUTODEV-LOG.md:182`) and was once known to be stale against `pyproject.toml` (`docs/QUESTIONS.md:97`).
- Failure scenario: a version floor is raised in `pyproject.toml` or the lock is edited by hand with an inconsistency. `--frozen` installs whatever the lock lists, the name-only test passes, CI and the image keep the old set while the manifest says otherwise. In the other direction, uv 0.4.x may judge a revision-5 lockfile out of date during `uv run` and test a freshly resolved set (not verified here).
- Suggested fix: `uv sync --locked`, then `uv run --no-sync …`; pin one exact uv version in one place and use it in CI and in both Dockerfiles.

Source: docs/audit/2026-12-27/files/c000.md

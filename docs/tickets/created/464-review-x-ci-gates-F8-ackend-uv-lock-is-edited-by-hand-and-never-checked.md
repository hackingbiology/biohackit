# [review] backend/uv.lock is edited by hand and never checked against pyproject.toml; three uv versions

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F8` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- `docs/QUESTIONS.md:590` (Q1424): "backend/uv.lock was edited by hand from the PyPI JSON (this lane cannot run `uv lock`): please run `uv lock --check` once." The same in `docs/ecosystem/x04-wsgi-server.md:25`. An earlier stale lock is in `docs/QUESTIONS.md:97`.
- Every consumer trusts the lock as it is:
  - `uv sync --frozen` in CI (`ci.yml:32`, `:85`) and in the image (`Dockerfile:38`);
  - `uv export --frozen` (`tools/audit/pip_audit_gate.py:54`);
  - `uv run --frozen` (`tools/mypy/mypy_gate.py:49`, `tools/mutmut/mutmut_gate.py:133`).
  - `--frozen` does not compare the lock with `pyproject.toml`; `--locked` and `uv lock --check` do (not re-verified). Neither of the last two appears in any script, workflow, Makefile or Dockerfile.
- The only check is `backend/tests/test_lockfile_sync.py:29-52`: the names of the runtime dependencies and of their transitive dependencies. It does not compare version ranges, extras, the dev group, markers or hashes. Lines `:55-68` are assertions about one hand-written entry.
- uv versions: `0.4.x` in CI (`ci.yml:24`, `:77`), `ghcr.io/astral-sh/uv:latest` in the image (`Dockerfile:32`), and the lock is at `revision = 5` (`backend/uv.lock:2`), written by a much newer uv (local state: `backend/.venv/pyvenv.cfg` names uv 0.13.7).
- `backend/pyproject.toml:24-40` lists the dev dependencies twice, as an extra and as a dependency group, with no check that they agree.

**Why it matters**

- A hand-written lock can be wrong in a way the name check cannot see: a range that is no longer satisfied, a missing marker, a wrong extra. Then CI, the image and the gate environments install something else than `pyproject.toml` asks for, without a message.
- Whether uv 0.4 reads a lock at revision 5 was not checked. If it does not, both backend CI jobs fail at the install step, and with F3 nobody is told.

**Suggested fix**

1. Add `uv lock --check` to `gates.sh` and to CI.
2. Use `--locked` instead of `--frozen` in CI and in the Dockerfile.
3. Pin one uv version in CI, in the image and on the server, and state it as `required-version` under `[tool.uv]`.
4. Give the lane a way to run `uv lock`, so that hand edits stop.
5. Then reduce `test_lockfile_sync.py` to what `uv lock --check` does not cover.

Source: docs/audit/2026-12-27/cross/ci-gates.md

# Ecosystem decision — x04 web server inside the one process (`biohackit serve`)

Method and categories: [README.md](README.md). Question answered: Q728 (docs/QUESTIONS.md). Every fact below was fetched on 2026-12-11; nothing is stated from memory.

**Decision: `biohackit serve` runs the Django WSGI application with waitress, imported lazily in `backend/biohackit/cli.py::run_server`.**

- Need: a production WSGI server that runs inside the one Python process on Linux, macOS and Windows, installs with no compiler and adds no second service.
- gunicorn stays a dependency for the current staging image (`docker-compose.staging.yml:27` starts it); `backend/Dockerfile` and the compose files are not changed by this task. Whether gunicorn can be dropped is a question for task e2 (one container).

## Server

### waitress
- **URL:** https://github.com/Pylons/waitress
- **Licence:** ZPL-2.1
- **Licence note:** PyPI `info.license` is `ZPL 2.1`, `info.license_expression` is empty, classifier `License :: OSI Approved :: Zope Public License`. api.github.com reports `NOASSERTION`, so PyPI and the licence file are the source. `LICENSE.txt` at tag v3.0.2 starts "Zope Public License (ZPL) Version 2.1" (https://raw.githubusercontent.com/Pylons/waitress/v3.0.2/LICENSE.txt).
- **AGPL-compatible:** yes (ZPL-2.1: the GNU list entry "Zope Public License, versions 2.0 and 2.1" says "This is a lax, permissive non-copyleft free software license which is compatible with the GNU GPL", https://www.gnu.org/licenses/license-list.html#Zope2.0; row added to the README table)
- **Last activity:** 2026-09-27
- **Decision:** adopt as dependency
- **Verified:** pypi.org/pypi/waitress/json (version 3.0.2, licence, `requires_python` `>=3.9.0`, no runtime `requires_dist`, `vulnerabilities` empty), api.github.com/repos/Pylons/waitress (`pushed_at` 2026-09-27T20:31:11Z, `archived` false), raw.githubusercontent.com (LICENSE.txt) and gnu.org licence list, 2026-12-11

## Notes

- Version: the newest release on PyPI at the fetch date is 3.0.2, uploaded 2024-11-16 (PyPI `urls[].upload_time`). The repository was pushed to on 2026-09-27, so the project is active but has had no release for about two years; PyPI classifies it `Development Status :: 6 - Mature`. Watch for a release (question Q1423).
- Dependencies: the PyPI metadata lists only `docs` and `testing` extras, so the base install adds one pure-Python wheel (`waitress-3.0.2-py3-none-any.whl`) and nothing else.
- Lock entry: `backend/uv.lock` was edited by hand from the PyPI JSON (`urls[].url`, `digests.sha256`, `size`, `upload_time_iso_8601`) because this lane may not run `uv lock`; the wheel was downloaded and its SHA-256 matched the locked hash (`c56d67fd…b5ed2e`). `backend/tests/test_lockfile_sync.py` checks the entry is declared and referenced.
- API used, read in the 3.0.2 wheel: `waitress.create_server(app, host=..., port=...)` binds the address and returns a server; `server.run()` serves until `KeyboardInterrupt`/`SystemExit` (`waitress/server.py`, `run`). A busy port raises `OSError` with `errno.EADDRINUSE` at `create_server` (run on 2026-12-11).
- Licence gate: the installed metadata string is `ZPL 2.1`; `tools/licence/check_licences.py` now maps it to `ZPL-2.1` and allows it (checked against the unpacked wheel on 2026-12-11: `allowed`).
- Not installed into the shared `backend/.venv` by this task: that environment is shared by every parallel lane, and a lane whose checkout does not yet allow ZPL-2.1 would fail its licence gate. CI installs it through `uv sync --frozen`. Locally the tests were run both ways (question Q1424).
- Give-back: none identified.

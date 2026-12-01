# Portability gate

`python3 tools/portability/check.py` (standard library only; run by `tools/autodev2/gates.sh` step "portability" and by the `portability` job in `.github/workflows/ci.yml`) keeps the default runtime self-contained (OpenSpec `x04-self-contained-runtime`, scenario "Portability gate"). It fails and prints `path:line: reason` when:

- a backend Python file imports `django.contrib.postgres` or references `RunSQL`, outside `backend/terminology/search_backends/` (files are parsed with `ast`, so docstrings, comments and strings do not count);
- `backend/pyproject.toml`, `backend/uv.lock`, `backend/requirements*.txt` or `frontend/package.json` declares a package whose name contains `timescale`;
- `docker-compose.yml` or `docker-compose.staging.yml` has a service that is not in `tools/portability/compose_services.json`.

**Allowlist** (`tools/portability/allowlist.json`, may only shrink): the historical migrations `backend/terminology/migrations/0005_loinc_search.py` and `0007_loinc_trgm_names.py`. The compose baseline may also only shrink. With `--base REF` (gates.sh passes `$BASE`, CI passes `origin/main`) the gate reads both files at the merge base with `git show` and fails when either grew; image tags are not checked (x04 e2 replaces them).

Exit codes: 0 clean, 1 violations, 2 the root or a scanned file cannot be read.

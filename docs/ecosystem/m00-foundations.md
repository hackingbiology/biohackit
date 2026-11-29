# Ecosystem scan — M00 foundations (retroactive)

Method, decision categories and licence table: [README.md](README.md). Change: `openspec/changes/m00-foundations`. Projects are those in `backend/pyproject.toml`, `frontend/package.json`, the M00 proposal and `docs/getbased-reuse-analysis.md`. All facts were fetched on 2026-11-24 (commands in the README); "last activity" is the GitHub `pushed_at` date. No give-back item was found (see [GIVEBACK.md](GIVEBACK.md)).

Not in scope of this scan: a PWA/service-worker library (none is in `frontend/package.json` today), and dev-only tooling (pytest, ruff, jest, eslint, typescript).

## Backend

### Django
- **URL:** https://github.com/django/django
- **Licence:** BSD-3-Clause
- **AGPL-compatible:** yes (BSD-3-Clause)
- **Last activity:** 2026-11-23
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/django/django and pypi.org/pypi/Django/json (license_expression), 2026-11-24

### Django REST framework
- **URL:** https://github.com/encode/django-rest-framework
- **Licence:** BSD-3-Clause
- **AGPL-compatible:** yes (BSD-3-Clause)
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Verified:** pypi.org/pypi/djangorestframework/json (license_expression); api.github.com reported `NOASSERTION` for the licence, so PyPI is the source; pushed_at from api.github.com, 2026-11-24

### djangorestframework-simplejwt
- **URL:** https://github.com/jazzband/djangorestframework-simplejwt
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-23
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/jazzband/djangorestframework-simplejwt and pypi.org (license field `MIT`), 2026-11-24

### django-allauth
- **URL:** https://codeberg.org/allauth/django-allauth
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-13
- **Decision:** adopt as dependency
- **Verified:** pypi.org/pypi/django-allauth/json (license_expression, Source URL); api.github.com/repos/pennersr/django-allauth for pushed_at (GitHub repo, not the Codeberg source URL), 2026-11-24

### psycopg
- **URL:** https://github.com/psycopg/psycopg
- **Licence:** LGPL-3.0
- **AGPL-compatible:** yes (LGPL-3.0, used as an unmodified library)
- **Last activity:** 2026-11-23
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/psycopg/psycopg and pypi.org (license_expression `LGPL-3.0-only`), 2026-11-24

### psycopg-binary
- **URL:** https://github.com/psycopg/psycopg
- **Licence:** LGPL-3.0
- **AGPL-compatible:** yes (LGPL-3.0, used as an unmodified library)
- **Last activity:** 2026-11-23
- **Decision:** adopt as dependency
- **Verified:** pypi.org/pypi/psycopg-binary/json (license_expression `LGPL-3.0-only`, project_urls Code = the psycopg repo, release 3.3.9 uploaded 2026-11-12) and api.github.com/repos/psycopg/psycopg (pushed_at), 2026-11-24
- **Licence note:** pre-compiled build of psycopg, same repository and licence; pulled in by the `psycopg[binary]` extra.

### django-environ
- **URL:** https://github.com/joke2k/django-environ
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-09-16
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/joke2k/django-environ and pypi.org (license field `MIT`), 2026-11-24

### django-timescaledb
- **URL:** https://github.com/jamessewell/django-timescaledb
- **Licence:** Apache-2.0
- **AGPL-compatible:** yes (Apache-2.0), but the PyPI classifier says BSD while its licence text says Apache-2.0; GitHub says Apache-2.0
- **Last activity:** 2025-04-10
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/schlunsen/django-timescaledb (redirects to jamessewell/django-timescaledb) and pypi.org/pypi/django-timescaledb/json, 2026-11-24. Last push is over seven months old; watch for a maintained fork.

### whitenoise
- **URL:** https://github.com/evansd/whitenoise
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-13
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/evansd/whitenoise and pypi.org (license_expression), 2026-11-24

### gunicorn
- **URL:** https://github.com/benoitc/gunicorn
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-12
- **Decision:** adopt as dependency
- **Verified:** pypi.org/pypi/gunicorn/json (license_expression); api.github.com reported `NOASSERTION`, so PyPI is the source; pushed_at from api.github.com, 2026-11-24

## Database

### PostgreSQL
- **URL:** https://github.com/postgres/postgres
- **Licence:** unknown
- **Licence note:** PostgreSQL licence (permissive text in the COPYRIGHT file); GitHub returned no SPDX id (`NOASSERTION`)
- **AGPL-compatible:** unknown — question in docs/QUESTIONS.md (the licence is not on the fetched GNU list page)
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Provisional:** yes, until the AGPL question is answered (README rule on separate-process servers). Images used: `timescale/timescaledb-ha:pg16` (docker-compose.yml:3, docker-compose.staging.yml:5) and `timescale/timescaledb:latest-pg16` (.github/workflows/ci.yml:14); both bundle PostgreSQL.
- **Verified:** raw.githubusercontent.com/postgres/postgres/master/COPYRIGHT and api.github.com/repos/postgres/postgres (GitHub mirror), 2026-11-24. Runs as a separate server process, not linked into our code.

### TimescaleDB
- **URL:** https://github.com/timescale/timescaledb
- **Licence:** unknown
- **Licence note:** Apache-2.0 outside `tsl/`; Timescale License inside `tsl/` (mixed, no single SPDX id; GitHub returned `NOASSERTION`)
- **AGPL-compatible:** unknown — Apache-2.0 part yes, Timescale License part unknown; question in docs/QUESTIONS.md
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Provisional:** yes, until the AGPL question is answered. Images: `timescale/timescaledb-ha:pg16` (docker-compose.yml:3, docker-compose.staging.yml:5) and `timescale/timescaledb:latest-pg16` (.github/workflows/ci.yml:14). Whether those builds include `tsl/` is unknown (docker not available to inspect them).
- **Verified:** raw.githubusercontent.com/timescale/timescaledb/main/LICENSE and api.github.com (`NOASSERTION`), 2026-11-24. Runs as a database extension in a separate server process; M00 uses a hypertable only.

## Frontend

### Next.js
- **URL:** https://github.com/vercel/next.js
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/vercel/next.js and registry.npmjs.org/next (license `MIT`), 2026-11-24

### React
- **URL:** https://github.com/react/react
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/facebook/react (redirects to react/react) and registry.npmjs.org/react, 2026-11-24

### Tailwind CSS
- **URL:** https://github.com/tailwindlabs/tailwindcss
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/tailwindlabs/tailwindcss and registry.npmjs.org/tailwindcss, 2026-11-24

## Process and prior art

### OpenSpec
- **URL:** https://github.com/Fission-AI/OpenSpec
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT)
- **Last activity:** 2026-11-24
- **Decision:** adopt as dependency
- **Verified:** api.github.com/repos/Fission-AI/OpenSpec and registry.npmjs.org/@fission-ai%2Fopenspec (npm package `@fission-ai/openspec`), 2026-11-24; CLI pinned at `@fission-ai/openspec@2.2.0`, licence MIT, node >=22.20.0 (registry.npmjs.org/@fission-ai/openspec/latest, fetched 2026-11-25), run by `tools/openspec/validate_gate.py` through `pnpm dlx`

### get-based
- **URL:** https://github.com/elkimek/get-based
- **Licence:** AGPL-3.0
- **AGPL-compatible:** yes (same licence)
- **Last activity:** 2026-11-22
- **Decision:** learn-from only
- **Verified:** api.github.com/repos/elkimek/get-based, 2026-11-24. No get-based code is imported in M00. Component-level reuse (biomarker schema, import pipeline) is analysed in `docs/getbased-reuse-analysis.md` and belongs to later module scans.

### pip-audit
- **URL:** https://github.com/pypa/pip-audit
- **Licence:** Apache-2.0
- **AGPL-compatible:** yes (Apache-2.0)
- **Last activity:** 2026-11-19
- **Decision:** adopt as dependency
- **Verified:** dev tool only, pinned `pip-audit==2.10.1` and run through `uvx` (isolated tool environment), never installed into `backend/.venv` because the licence gate scans that venv. Sources: pypi.org/pypi/pip-audit/json (version 2.10.1, classifier `License :: OSI Approved :: Apache Software License`) and api.github.com/repos/pypa/pip-audit (spdx `Apache-2.0`, pushed 2026-11-19, not archived), fetched 2026-11-25

### semgrep
- **URL:** https://github.com/semgrep/semgrep
- **Licence:** LGPL-2.1-or-later
- **AGPL-compatible:** unknown (the README licence table has no LGPL-2.1 row; moot because the tool is run as a separate process and is not linked into or shipped with our code, see docs/QUESTIONS.md Q40)
- **Provisional:** yes
- **Last activity:** 2026-11-25
- **Decision:** adopt as dependency
- **Verified:** pinned `semgrep==1.187.0` (latest on PyPI), run through `uvx` in an isolated tool environment by `tools/semgrep/semgrep_gate.py`, never installed into `backend/.venv` (the licence gate scans it) or `frontend/node_modules`. Sources: https://pypi.org/pypi/semgrep/json (version 1.187.0, `license_expression` LGPL-2.1-or-later) and https://api.github.com/repos/semgrep/semgrep (spdx `LGPL-2.1`, pushed 2026-11-25), fetched 2026-11-25.
- **Licence note:** The GitHub API reports `LGPL-2.1`; PyPI `license_expression` says LGPL-2.1-or-later. The p/django and p/typescript Semgrep Registry rules, licence "Semgrep Rules License v1.0" (https://github.com/semgrep/semgrep-rules, LICENSE file; terms at https://semgrep.dev/legal/rules-license). Terms: use "only for your own internal business purposes"; no distribution of the rules or making them available "as a service". The gate downloads the rules at scan time and prints only findings; the rules are not copied into this repository or shipped. They are not open source, so they are a scan input only. Whether CI of an open project counts as "internal business purposes" is unknown, see Q40.

### mypy and django-stubs
- **URL:** https://github.com/python/mypy and https://github.com/typeddjango/django-stubs
- **Licence:** MIT
- **AGPL-compatible:** yes (MIT is permissive); run as a separate dev-time process, not shipped
- **Licence note:** both tools and django-stubs-ext (pulled in by django-stubs) are MIT.
- **Provisional:** no
- **Last activity:** 2026-11-25
- **Decision:** adopt as dependency
- **Verified:** pinned `mypy==2.4.1` and `django-stubs==6.1.2` (latest on PyPI), added with `uv run --project backend --isolated --frozen --with ...` by `tools/mypy/mypy_gate.py`, so they never enter `backend/.venv` (the licence gate scans it) or `backend/uv.lock`. Sources, fetched 2026-11-25: https://pypi.org/pypi/mypy/json (2.4.1, `license_expression` MIT, requires Python >=3.10), https://pypi.org/pypi/django-stubs/json (6.1.2, `license_expression` MIT, requires Python >=3.11, extra `compatible-mypy` = `mypy<2.5,>=1.13`, requires `django-stubs-ext>=6.0.2`), https://pypi.org/pypi/django-stubs-ext/json (6.1.2, MIT), https://api.github.com/repos/typeddjango/django-stubs (spdx MIT, not archived). The GitHub API gives spdx `NOASSERTION` for python/mypy (not archived); PyPI says MIT. Compatibility: mypy 2.4.1 satisfies `<2.5,>=1.13`; the real gate run on the locked Django 5.2.19 and Python 3.12 passes, which is the only compatibility evidence beyond the metadata.

### mutmut
- **URL:** https://github.com/boxed/mutmut
- **Licence:** BSD-3-Clause
- **AGPL-compatible:** yes (BSD-3-Clause is permissive); run as a separate dev-time process, not shipped
- **Provisional:** no
- **Last activity:** 2026-11-19
- **Decision:** adopt as dependency
- **Verified:** pinned `mutmut==3.8.1` (latest on PyPI), added with `uv run --project <scratch copy of backend> --isolated --frozen --with mutmut==3.8.1` by `tools/mutmut/mutmut_gate.py`, so it never enters `backend/.venv` (the licence gate scans it) or `backend/uv.lock`. Sources, fetched 2026-11-25: https://pypi.org/pypi/mutmut/json (3.8.1, `license_expression` BSD-3-Clause, requires Python >=3.10, repository https://github.com/boxed/mutmut) and https://api.github.com/repos/boxed/mutmut (spdx BSD-3-Clause, pushed 2026-11-19, not archived). The gate runs mutmut in a scratch copy of backend/ in a temp dir, with pytest-django project discovery off so the mutated copy is the one imported.

### Playwright
- **URL:** https://github.com/microsoft/playwright
- **Licence:** Apache-2.0
- **AGPL-compatible:** yes (Apache-2.0); dev dependency of the mobile gate, not shipped to users (Q501)
- **Provisional:** yes, the pinned version is not the latest one (Q526)
- **Last activity:** 2026-11-27
- **Decision:** adopt as dependency
- **Verified:** `@playwright/test` pinned to `1.61.1` in `frontend/package.json` devDependencies. It is the newest release whose `engines.node` is `>=18`; `1.62.0` and later, up to the latest `1.65.1`, say `>=20`, and the host runs Node 18.19.1. Sources, fetched 2026-11-29: https://registry.npmjs.org/@playwright/test (1.61.1, licence Apache-2.0, published 2026-06-23, depends on `playwright` 1.61.1), https://registry.npmjs.org/playwright/1.61.1 and https://registry.npmjs.org/playwright-core/1.61.1 (both Apache-2.0, `>=18`), https://api.github.com/repos/microsoft/playwright (spdx Apache-2.0, pushed 2026-11-27, not archived). Run only by `tools/mobile/mobile_gate.py` in a scratch copy of `frontend/`; `playwright install --only-shell chromium` downloaded "Chrome Headless Shell 149.0.7827.55" from cdn.playwright.dev into `~/.cache/ms-playwright` and it launched on this host on 2026-11-29.
- **Licence note:** The licence of the downloaded Chromium build was not fetched; it is a test tool on the developer machine and in CI and is not distributed with biohack.it.

### axe-core
- **URL:** https://github.com/dequelabs/axe-core
- **Licence:** MPL-2.0
- **AGPL-compatible:** yes (MPL-2.0); dev dependency of the mobile gate, not shipped to users (Q501)
- **Provisional:** yes, the pinned version is not the latest one (Q526)
- **Last activity:** 2026-11-25
- **Decision:** adopt as dependency
- **Verified:** `@axe-core/playwright` pinned to `4.13.0` in `frontend/package.json` devDependencies; it brings `axe-core` 4.13.0. `4.14.0` and the latest `4.14.1` declare `engines.node >=22.12.0`; 4.13.0 declares none. Sources, fetched 2026-11-29: https://registry.npmjs.org/@axe-core/playwright (4.13.0, licence MPL-2.0, published 2026-08-11, depends on `axe-core ~4.13.0`, peer `playwright-core >= 1.0.0`, repository https://github.com/dequelabs/axe-core-npm), https://registry.npmjs.org/axe-core/4.13.0 (MPL-2.0), https://api.github.com/repos/dequelabs/axe-core (spdx MPL-2.0, pushed 2026-11-25, not archived) and https://api.github.com/repos/dequelabs/axe-core-npm (spdx MPL-2.0, pushed 2026-11-24, not archived). The touch-target check reuses the axe rule `target-size` instead of custom code: in the installed `axe.js` of 4.13.0 the rule has `enabled: false`, tags `wcag22aa` and `wcag258`, `matches: 'widget-not-inline-matches'` and the checks `target-size` (`minSize: 24`) and `target-offset` (`minOffset: 24`); the gate turns it on by name (Q527).

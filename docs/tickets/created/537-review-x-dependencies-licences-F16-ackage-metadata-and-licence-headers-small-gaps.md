# [review] Package metadata and licence headers: small gaps

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:**
  - `backend/pyproject.toml:5` names `README.md`; `backend/` has no such file. The file has no `[build-system]` table, so the project is not installable as a package (`backend/uv.lock:17`: `source = { virtual = "." }`) and the `biohackit` command of `backend/pyproject.toml:21-22` is not created (`openspec/changes/x04-self-contained-runtime/tasks.md:23`: "until then `python -m biohackit.cli serve`").
  - `backend/pyproject.toml:24-40`: the development packages are listed twice, as an extra and as a dependency group. In a published package the extra becomes public.
  - `backend/pyproject.toml:7` uses the table form of `license`; the current form is a licence expression plus `license-files`.
  - `frontend/package.json:2-4` has no `license` field.
  - The licence is written as "AGPL-3.0" in `README.md:5`, `openspec/project.md:7` and `docs/foundation.md:17`, and as "AGPL-3.0-or-later" in the file headers and in `backend/pyproject.toml:7`. The two differ on whether later versions apply.
  - Files without a licence header: `backend/core/phenoage.py:1`, `backend/demo/patterns.py:1`, `frontend/src/app/globals.css:1`, 16 of the 27 Python files under `tools/` (for example `tools/licence/check_licences.py:1`, `tools/crawl/crawl.py:1`, `tools/autodev2/orchestrator.py:1`), `tools/autodev2/gates.sh:1`, and the build scripts under `brand/`, `whitepaper/` and `openspec/`.
  - `frontend/eslint.config.mjs:8` imports `@eslint/eslintrc`, which is not declared in `frontend/package.json:19-38`.
- **Why it matters:** these gaps surface when the package of x04 e1 is built and when someone reuses a single file.
- **Suggested fix:** settle them in the packaging task (x04 e1): build system, readme, one place for development packages, licence expression and licence files, the missing headers, one spelling of the licence everywhere, and the undeclared import.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md

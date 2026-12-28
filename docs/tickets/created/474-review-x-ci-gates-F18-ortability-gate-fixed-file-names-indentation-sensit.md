# [review] Portability gate: fixed file names, indentation-sensitive parsing, image names not checked

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- `tools/portability/check.py:33` reads `docker-compose.yml` and `docker-compose.staging.yml` only. A service in a new compose file is not seen.
- `:46` and `:175-186`: a service is a line with exactly two spaces of indentation. A file indented with four spaces, or written in flow style, yields no service and passes.
- Image names are not checked (`docs/portability-gate.md:9`). `docker-compose.yml:3` still starts a TimescaleDB image, although "TimescaleDB is dropped" (`docs/ROADMAP.md:21`). `.env.example:15` still describes it.
- Python: the check finds imports of `django.contrib.postgres` and the name `RunSQL` (`check.py:60-82`). Raw SQL through `connection.cursor()`, `RawSQL` or `schema_editor.execute()` outside the adapter is not detected. None exists today outside `backend/terminology/search_backends/`.

**Why it matters**

- The gate protects the x04 design principle. Each gap is a way to add a second service or database-specific code while the gate stays green.

**Suggested fix**

1. Read every compose file found by a glob.
2. Fail when a compose file has a `services:` key and the parser finds no service.
3. Flag image names that contain `timescale`.
4. Extend the syntax check to `RawSQL`, `.raw(` and `cursor()` outside the adapter.

Source: docs/audit/2026-12-27/cross/ci-gates.md

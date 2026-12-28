# [review] App boundaries do not match capabilities

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - `core` is both the shared kernel and the labs module: it is mounted as `/api/labs/`
    (`backend/biohackit/api_urls.py:17`) and still described as "Base domain stubs"
    (`backend/core/models.py:2`); it also holds the cadence type, the decimal helper and the
    middleware.
  - `core` and `terminology` depend on each other: `backend/core/models.py:16-17` imports
    terminology; `backend/terminology/models.py:11-12` imports `accounts` and `core`;
    `backend/terminology/models.py:79`, `:101` point at `core.Biomarker`; their migrations
    interleave (`backend/core/migrations/0003_coded_biomarker_fields.py`,
    `backend/terminology/migrations/0001_initial.py`,
    `backend/terminology/migrations/0002_range_models.py`,
    `backend/core/migrations/0006_lab_report_lab_result.py`).
  - `protocols` holds 16 models and about 25 modules: protocols, intakes, constraints, therapies,
    nutrition, exercise, the daily log and two exporters (`backend/protocols/models.py`).
  - Two models are dead (`backend/core/models.py:29-39`, `:154-182`).
  - `demo` is always installed (`backend/biohackit/settings.py:72`) and runs a query on every
    protocol save of a real instance (`backend/demo/models.py:110-121`).
  - `docs/architecture.md` lists a TimescaleDB table that is now an empty migration
    (`docs/architecture.md:17`, `backend/core/migrations/0002_measurement_hypertable.py:2-6`) and
    does not list `protocols`, `demo`, `jobs` or the single-process runtime.
- Why it matters: about ten capabilities follow. Without a target map each will land in
  `protocols` or `core`, and moving a model later means moving its table and its migration
  history.
- Suggested fix: agree the target app map now (for example reference data, labs, catalog,
  protocols, daily log, planning, studies, safety, evidence, dashboards, genomics, inventory,
  delegation, open data) and move `Biomarker` next to the ranges. Generate the architecture page
  from `INSTALLED_APPS` and the URL table.

Source: docs/audit/2026-12-27/cross/architecture.md

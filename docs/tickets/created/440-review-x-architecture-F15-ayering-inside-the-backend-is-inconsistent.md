# [review] Layering inside the backend is inconsistent

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - Write rules live in a view module and are imported under private names by another module:
    `backend/core/lab_import.py:25-32`.
  - View modules import each other's private helpers: `backend/protocols/daily_log_views.py:17`,
    `backend/protocols/exercise_views.py:20-22`, `backend/protocols/nutrition_views.py:22`; service
    modules do the same, also across apps: `backend/protocols/exercise.py:22-24`,
    `backend/core/result_ranges.py:16-22`, `backend/core/completeness.py:16`. `_body` exists four times
    (`backend/protocols/views.py:110`, `backend/protocols/therapy_views.py:26`,
    `backend/substances/views.py:71`, `backend/substances/product_views.py:41`).
  - Service code depends on the HTTP framework, so a non-HTTP caller has to catch DRF errors:
    `backend/protocols/services.py:12-15`, `backend/demo/load.py:27-29`.
  - Derived columns and validation run inside `save()` (`backend/core/models.py:90-106`,
    `:173-182`, `:336-345`), so a bulk load (a snapshot import, a pack loader) bypasses them or has
    to save row by row.
  - Three serialisation styles: DRF serializers (`backend/accounts/serializers.py`,
    `backend/terminology/serializers.py`), dict builders in views
    (`backend/protocols/views.py:57-84`), dict builders in services
    (`backend/protocols/exercise.py:91-96`, `backend/protocols/nutrition.py:192-198`).
  - Strict typing covers three apps (`tools/mypy/strict_apps.txt:1-3`), not `protocols`, `core`
    or `accounts`, and the protocol facets are `dict[str, Any]` throughout.
- Why it matters: M05-M12 add callers that are not views (jobs, exports, the agent gateway,
  loaders). Without a stable service boundary each will re-implement or import view internals.
- Suggested fix: one layout per app (models, domain services with domain exceptions, read
  selectors, an `api` package), a small shared API toolkit (body, dates, pagination, error
  handler, owner base view), typed item classes for the protocol facets, and an import rule
  checked by a gate (the repository already writes such gates in the standard library).

Source: docs/audit/2026-12-27/cross/architecture.md

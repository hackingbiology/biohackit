# Dashboard API

Owner dashboard routes under `/api/dashboard/`. Source: `backend/dashboards/views.py`, `backend/dashboards/ports.py`, `backend/dashboards/urls.py`. Default API authentication (JWT or browser session cookie): no valid credentials gives `401`. Throttled per user under scope `dashboard` (default `60/min`, `DASHBOARD_THROTTLE_RATE`): over the limit `429`.

## `GET /api/dashboard/`

Returns the dashboard of the signed-in person as one JSON object (contract: `openspec/contracts/m09/api.json`, schema `Dashboard`). No user id is in the path: only the caller's own data can be returned. Reading stores nothing and calls no AI model. The answer is computed at request time.

- `person`: public display name of the signed-in person (never the e-mail address); `as_of`: current UTC date in `YYYY-MM-DD`.
- `attention`: `{items, plan_status, plan_gaps}`. For a person without data, `items` is empty, `plan_status` is `unavailable` with reason `module_not_available` until M05 exists, and `plan_gaps` is `null`.
- `headline`: for a person without data `kind` is `coverage`, `age_delta` is `null`, `reason` is `no_clock_reading`, `missing` is empty and `coverage` has zero groups, no newest result and `newest_days: null`.
- `actions`: quick action codes with `count` (`null` except `confirm_results`). For a person without data: `add_lab_report`, `import_csv`, `describe_protocol`, `prepare_for_doctor`.
- `protocols`: list of protocol lines (empty for a person without data).
- `groups_status`, `groups_reason`, `groups`: grouping state and groups with their tiles; with no grouping stored, `groups_status` is `not_determinable`, `groups_reason` is `no_groups_defined` and `groups` is empty.
- `clocks`: clock readings (empty until M09 clocks exist).
- `later`: parts supplied by other modules; until they exist each item is `{code, status: "unavailable", reason: "module_not_available"}` for `cohort`, `percentile` and `evidence`.

# Planner API

Routes under `/api/planner/`. Source: `backend/planning/views.py`, `backend/planning/selectors.py`, `backend/planning/serializers.py`. Default API authentication (JWT or browser session cookie): no valid credentials gives `401`. Throttled per user under scope `planner` (default `60/min`, `PLANNER_THROTTLE_RATE`): over the limit `429`. Contract: `openspec/contracts/m05/api.json`, with notes in `docs/contracts/m05.md`.
## `GET /api/planner/plan/`

Returns the plan of tests of the signed-in person for one day: which tests belong in it, why, when each is due, and what could not be checked. No user id is in the path: only the caller's own protocols and results are read. The plan is computed at each request by fixed rules. Nothing is stored and no AI model is called.

Query parameter:

- `as_of` (optional): the day of the plan as `YYYY-MM-DD`, at most one day before or after the server's UTC date. Without it, the server's UTC date. Anything else is a `400` with one message under `as_of`.

The answer holds codes, never sentences. A missing value is `null`, never a left-out key.

- `as_of`: the day the plan is computed for. The same day and the same data give the same answer.
- `gaps`: what could not be checked, for example `no_safety_rules` while no safety rule is stored. While this list is not empty, nobody may say that everything is on time. The keys each code fills in are listed in `docs/contracts/m05.md`.
- `items`: one line for each analyte, in the order of the LOINC codes.
  - `types`, `status`, `due_on`, `days_overdue`: the status and the date come from the first of the `reasons`.
  - `reasons`: why the test is there, each with its own interval, dates and status. A stored rule comes with its quotation, source, origin and review, and with its `area`: `us`, `eu`, `cn`, `international` or `none` (a source of no area). When two areas have a rule for the same substance and test, both are there, each with its own interval and date. Nothing is averaged, and `gives_interval` is true for at most one rule of each area.
  - `last_result`: date, validation state, get-based import flag and report of the last valid result. The value of the result is never sent.
  - `requirements`: the stored preparations of the test, each with its source. An empty list means that none is stored, not that none is needed.
  - `projected_dates`: later dates, up to 366 days after `as_of`. They repeat the interval of the first reason, counted from the due date or, when that has passed, from `as_of`. None is on or before `as_of`. A paused test, or one without an interval, has none.

A rule whose review raised a doubt is not used. The gap `rule_contested` names it with its `area` and the text of the review, without its interval or its quotation. It does not hide a rule in use of another area.

No safety rule is stored yet, so today every plan says `no_safety_rules` and lists only the tests the person declared in a protocol.

## `GET|PUT /api/planner/setting/`

Within how many days the signed-in person groups tests. No user id is in the path: each person reads and changes only their own number. The plan uses it from the next request: a test due inside that many days is `coming_up`, a later one is `planned`. No due date changes. Blood draws are not proposed yet.

`GET` always answers `200` with `{"window_days": <number or null>}`. `null` means that the person has chosen nothing; the plan then counts zero days. Reading stores nothing.

`PUT` takes `{"window_days": <number>}`, a whole number from 0 to 366, replaces the earlier choice and returns the stored one. There is no way back to `null`. A refusal is a `400` with one message, and nothing is stored:

- under `window_days`: the key is missing, or its value is `null`, `true`, `false`, text, a decimal (also `7.0`) or outside the limits;
- under `detail`: the body is not a JSON object, holds another key, or the value holds a NUL character.

With a browser session, `PUT` needs the CSRF token (`403` without it).

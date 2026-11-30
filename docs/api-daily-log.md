# Daily log API

Read-only endpoints under `/api/daily-log/`. Source: `backend/protocols/daily_log_views.py`, `backend/protocols/daily_schedule.py`, `backend/protocols/therapy_schedule.py`, `backend/protocols/daily_log_urls.py`. Default API authentication (JWT or session cookie): no valid credentials gives `401`. Only your own events are ever returned.

## `GET /api/daily-log/intakes/?date=YYYY-MM-DD`

Lists the intake events due on `date`, grouped by slot. A missing or invalid `date` gives `400` with a message under `date`. Reading never changes a state and sends no push, email or other message.

- `groups`: a list of `{slot, intakes}`. `slot` is the `schedule` text the intervention carries in its protocol version snapshot; intakes whose snapshot has none are in the last group with `slot` empty. Groups and rows are in a fixed order, so two calls return identical JSON. The query count does not depend on the number of events.
- Each intake has `id`, `protocol`, `intervention_key`, `intervention` (name), `occurrence_index`, `dose` (`amount`, `unit`, `basis` (default `absolute`), `provenance` and `provenance_source` exactly as in the snapshot; empty text when the snapshot has none, never a default. A `per_body_weight` dose also has `absolute_dose: null`: no absolute dose is derived from it), `slot` and `state` (`null` while pending).
- `reminders`: one entry per due event whose `state` is `null`, with `event_id`, `intervention`, `slot` and a plain `message`. They are shown in the app only.

## `GET /api/daily-log/today/?date=YYYY-MM-DD`

Source: `backend/protocols/today.py`. Everything due for you on `date`, in one list. A missing or invalid `date` gives `400`. Reading writes nothing and sets no state. It reuses the intake schedule, the therapy session list and the exercise session computation; no schedule is computed a second way. Planned measurements are not listed until M05 exists.

- `date`: the date read.
- `items`: intakes first, then therapy sessions, then exercise sessions, each in the order of its own list. Each has `kind` (`intake`, `therapy_session` or `exercise_session`), `id` (intakes and therapy sessions) or `key` (exercise sessions, `date/kind/occurrence`), `name`, `time` (the intake's slot text, or `null`), `state` (`null` until you mark it) and `mark_url`.
- `mark_url`: an intake is marked with `POST` on its URL (below), a therapy session with `POST /api/protocols/therapy-sessions/<id>/state/`, an exercise session with `PUT` on `/api/protocols/exercise/sessions/<date>/<kind>/<occurrence>/`.

## `POST /api/daily-log/intakes/<id>/state/`

Source: `backend/protocols/daily_log_views.py`, `backend/protocols/intake.py`. Marks one of your intakes. Body: `{state, amount?, unit?}` with `state` one of `done`, `partial`, `skipped`, `missed`; an amount needs a unit and is allowed only with `done` or `partial`. Any other key, an unknown state or a bad amount gives `400` with the reason; another user's id gives `404`. The answer is `{id, state, amount, unit}`. Only that event changes.

## `GET /api/daily-log/therapy-sessions/?date=YYYY-MM-DD` or `?from=YYYY-MM-DD&to=YYYY-MM-DD`

Source: `backend/protocols/therapy_schedule.py`. Lists your stored therapy sessions due on one day (`date`) or in a range (`from` and `to`, both included, at most 31 days, Q376). The range form is what a calendar view reads; there is no separate calendar model yet (Q377). Give either `date` or both `from` and `to`: anything else, an invalid date, a `to` before `from` or a longer range gives `400`. Reading creates no session, never changes a state and sends no push, email or other message. Only sessions already created with `POST /api/protocols/therapies/<id>/sessions/` are listed.

The list is paged: 100 sessions per page, `page_size` up to 500, `page` from 1 (a page past the end gives `404`). The read is rate limited per user (scope `daily_therapy_sessions`, 60 per minute by default, `DAILY_THERAPY_SESSIONS_THROTTLE_RATE`); above it the answer is `429`. Both numbers are engineering defaults, not measured (Q376).

- `from`, `to`: the dates read (equal when `date` was given).
- `count`: how many sessions the range holds in all. `next`, `previous`: the address of the next and previous page, or `null`.
- `sessions`: the sessions of this page. Each has `id`, `therapy`, `therapy_type` (the name of the therapy type), `due_date`, `occurrence_index` and `state` (`done`, `partial`, `skipped`, `missed`, or `null` while pending). The order is fixed: by due date, then therapy type name, then therapy, then occurrence. The query count does not depend on the number of sessions.
- `therapies`: one entry per therapy that has a session on this page, keyed by the therapy id (as text). Each has `therapy_type` and `values` (a list of `{parameter, value, unit}` exactly as you entered them; a parameter without a value is absent, nothing is filled in). The values are given here once, not on every session.
- `reminders`: one entry per session of this page whose `state` is `null`, with `event_id`, `therapy_type`, `due_date` and a plain `message` that names the therapy type. A session with any of the four states has none. They are shown in the app only.

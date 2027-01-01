# Daily log API

Endpoints under `/api/daily-log/`: the lists of a day, and the marks of its intakes. Source: `backend/protocols/daily_log_views.py`, `backend/protocols/due_intakes.py`, `backend/protocols/daily_schedule.py`, `backend/protocols/therapy_schedule.py`, `backend/protocols/daily_log_urls.py`. Default API authentication (JWT or session cookie): no valid credentials gives `401`. Only your own events are ever returned.

## `GET /api/daily-log/intakes/?date=YYYY-MM-DD`

Lists the intakes due on `date`, grouped by slot. They are computed from your protocols each time: nothing has to be created first. An intake is due when

- the protocol version in effect on that day is active, and the day is not before the first day of the protocol;
- the intervention has a typed schedule (`cadence`) that falls on that day, counted from `cadence_start`, or from the first day of the protocol when there is none.

An intervention with only a free-text schedule, or with `as_needed`, is never due. The first kind is named in `no_schedule`. The dose is the one of the version in effect on that day, so an earlier day keeps its earlier dose. An intake you already marked stays listed with the dose it was marked for, also when the plan changed on the same day, and it is not asked a second time (see "When the plan changes during the day"). A missing or invalid `date` gives `400` with a message under `date`. Reading never changes a state and sends no push, email or other message.

- `groups`: a list of `{slot, intakes}`. `slot` is the `schedule` text the intervention carries in its protocol version snapshot; intakes whose snapshot has none are in the last group with `slot` empty. Groups and rows are in a fixed order, so two calls return identical JSON. The query count does not depend on the number of protocols or intakes.
- Each intake has `id` (the stored mark; `null` until you mark it), `mark_url` (its address, for the two calls below), `protocol`, `intervention_key` (position in the version, from 0), `intervention` (name), `occurrence_index`, `dose` (`amount`, `unit`, `basis` (default `absolute`), `provenance` and `provenance_source` exactly as in the snapshot; empty text when the snapshot has none, never a default. A `per_body_weight` dose also has `absolute_dose: null`: no absolute dose is derived from it), `slot`, `state` (`null` until you mark it) and `marked_before_change` (`true` for a mark made under an earlier version that the version in effect does not ask; `false` for every other intake).
- `reminders`: one entry per due intake whose `state` is `null`, with `mark_url`, `intervention`, `slot` and a plain `message`. They are shown in the app only.
- `no_schedule`: the interventions without a typed schedule, of each protocol that is active on that day and has begun. Each has `protocol` (its id), `protocol_title`, `intervention_key` (position in the version, from 0), `intervention` (name) and `schedule` (the free text of the plan, empty when there is none). They are in the order of the protocol id, then of the position. They are never due, have no reminder and cannot be marked: add a schedule in the protocol to tick them off. An intervention with `as_needed` is not listed (Q4023).
- `has_schedule`: `true` when a protocol that is active on that day has at least one typed schedule, also when nothing is due on the day (Q4024).

Only marks are stored. An older stored row without a state is ignored (Q4025).

### When the plan changes during the day

An intake is the same in two versions of a protocol when four things are equal: the protocol, the name of the intervention (upper and lower case and extra spaces do not count), its order among the interventions with that name, and which intake of the day it is.

- A mark of an earlier version that matches an intake of the version in effect is shown once, with its own `mark_url` and the dose it was made for. The version in effect does not ask that intake.
- A mark without a match stays listed with `marked_before_change` `true`: the protocol was paused, or the intervention was renamed, removed or is no longer due on that day.
- When you clear a mark, the version in effect asks its intake, if it holds it. Read the list again after clearing.
- A day that already held two marks of one intake keeps both; none is deleted (Q3899).

## `GET /api/daily-log/today/?date=YYYY-MM-DD`

Source: `backend/protocols/today.py`. Everything due for you on `date`, in one list, with the intakes you marked on it. It has no `marked_before_change` (Q3897). A missing or invalid `date` gives `400`. Reading writes nothing and sets no state. It reuses the intake schedule, the therapy session list and the exercise session computation; no schedule is computed a second way. Planned measurements are not listed until M05 exists.

- `date`: the date read.
- `items`: intakes first, then therapy sessions, then exercise sessions, each in the order of its own list. Each has `kind` (`intake`, `therapy_session` or `exercise_session`), `id` (therapy sessions, and intakes once they are marked; `null` before) or `key` (exercise sessions, `date/kind/occurrence`), `name`, `occurrence_index` (intakes only: which intake of the day it is for that intervention, from 1), `time` (the intake's slot text, or `null`), `state` (`null` until you mark it), `mark_url` and `mark_method`.
- `no_schedule`: the same list as in `GET /api/daily-log/intakes/`. It is beside `items`, because nothing in it is due (Q4022).
- `mark_url` and `mark_method`: where and how the item is marked. An intake takes `PUT` on its address (below), a therapy session `POST` on `/api/protocols/therapy-sessions/<id>/state/`, an exercise session `PUT` on `/api/protocols/exercise/sessions/<date>/<kind>/<occurrence>/`.

## `PUT|DELETE /api/daily-log/intakes/<protocol>/<version>/<key>/<day>/<occurrence>/`

Source: `backend/protocols/daily_log_views.py`, `backend/protocols/due_intakes.py`. Marks one intake, or clears its mark. Use the `mark_url` of the lists: it names the protocol, the number of its version, the position of the intervention in that version (from 0), the day and which intake of the day it is (from 1).

- `PUT` takes `{state, amount?, unit?}`, with the rules of the next section, and answers `{id, state, amount, unit}`. The first mark stores one row; marking again changes that row.
- `DELETE` removes the mark and answers `204`. The intake is then without a state again. An intake that is due and not marked stays as it is and also gives `204` (Q3775).
- `404`: the intake is neither due on that day nor marked, or is of another person. Nothing is stored.
- `409` (`PUT` only): the same intake already has a mark under another version of that day. The body is `{detail, mark_url}`, where `mark_url` is the address of that mark: change or clear it there. Nothing is stored.
- `400`: a day more than 366 days back, or more than one day after the server's date (Q2621), a day that is not a date, or a wrong body. Nothing is stored.
- `429`: over the rate limit that this route shares with the next two (scope `intake_state`, 60 per minute by default).

## `POST|DELETE /api/daily-log/intakes/bulk/`

Source: `backend/protocols/daily_log_views.py`, `backend/protocols/due_intakes.py`. Marks several intakes of one day as done with one action, and undoes that action.

- `POST` takes `{date, items}`. Each item is `{protocol, version, key, occurrence}`, the four numbers of a `mark_url`. Every intake that is due and not marked gets the mark that `PUT` with `{"state": "done"}` stores, in one transaction. One already marked, also under another version of that day, is left alone.
- The answer is `{date, marked_at, items}`: `items` names only the intakes this action marked, and `marked_at` is the moment all these marks have. When nothing was marked, `items` is empty and `marked_at` is `null`.
- `DELETE` takes that answer, unchanged, as its body. It removes the marks that still have that `marked_at` and answers `{date, items}` with the intakes it cleared. A mark made before the action or changed after it has another moment and stays (Q4072). An intake cleared in the meantime is passed over, also when the plan has changed since.
- `404`: an item is neither due on that day nor marked, or is of another person. Nothing is stored or removed, also for the other items.
- `400`: a day out of the bounds of the route above, a body with a missing or another key, a number that is not an integer, the same intake twice, or a list that is empty or longer than 500 (Q4074). Nothing is stored or removed.
- `429`: over the rate limit shared with the routes that mark one intake (scope `intake_state`). One action is one request.

The number of reads does not depend on the number of intakes. Django splits a write in parts of 90 rows on SQLite and a removal in parts of 100 rows.

## `POST /api/daily-log/intakes/<id>/state/`

Source: `backend/protocols/daily_log_views.py`, `backend/protocols/due_intakes.py`. Changes a stored mark, by the `id` of the lists. It never makes a first mark: an intake without a mark gives `404` and nothing is stored; mark it with `PUT` on its address. Body: `{state, amount?, unit?}` with `state` one of `done`, `partial`, `skipped`, `missed`; an amount needs a unit and is allowed only with `done` or `partial`. Any other key, an unknown state or a bad amount gives `400` with the reason; another user's id gives `404`. The answer is `{id, state, amount, unit}`. Only that intake changes.

## `GET /api/daily-log/therapy-sessions/?date=YYYY-MM-DD` or `?from=YYYY-MM-DD&to=YYYY-MM-DD`

Source: `backend/protocols/therapy_schedule.py`. Lists your stored therapy sessions due on one day (`date`) or in a range (`from` and `to`, both included, at most 31 days, Q376). The range form is what a calendar view reads; there is no separate calendar model yet (Q377). Give either `date` or both `from` and `to`: anything else, an invalid date, a `to` before `from` or a longer range gives `400`. Reading creates no session, never changes a state and sends no push, email or other message. Only sessions already created with `POST /api/protocols/therapies/<id>/sessions/` are listed.

The list is paged: 100 sessions per page, `page_size` up to 500, `page` from 1 (a page past the end gives `404`). The read is rate limited per user (scope `daily_therapy_sessions`, 60 per minute by default, `DAILY_THERAPY_SESSIONS_THROTTLE_RATE`); above it the answer is `429`. Both numbers are engineering defaults, not measured (Q376).

- `from`, `to`: the dates read (equal when `date` was given).
- `count`: how many sessions the range holds in all. `next`, `previous`: the address of the next and previous page, or `null`.
- `sessions`: the sessions of this page. Each has `id`, `therapy`, `therapy_type` (the name of the therapy type), `due_date`, `occurrence_index` and `state` (`done`, `partial`, `skipped`, `missed`, or `null` while pending). The order is fixed: by due date, then therapy type name, then therapy, then occurrence. The query count does not depend on the number of sessions.
- `therapies`: one entry per therapy that has a session on this page, keyed by the therapy id (as text). Each has `therapy_type` and `values` (a list of `{parameter, value, unit}` exactly as you entered them; a parameter without a value is absent, nothing is filled in). The values are given here once, not on every session.
- `reminders`: one entry per session of this page whose `state` is `null`, with `event_id`, `therapy_type`, `due_date` and a plain `message` that names the therapy type. A session with any of the four states has none. They are shown in the app only.

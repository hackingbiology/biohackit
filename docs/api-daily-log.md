# Daily log API

Read-only endpoint under `/api/daily-log/`. Source: `backend/protocols/daily_log_views.py`, `backend/protocols/daily_schedule.py`, `backend/protocols/daily_log_urls.py`. Default API authentication (JWT or session cookie): no valid credentials gives `401`. Only your own events are ever returned.

## `GET /api/daily-log/intakes/?date=YYYY-MM-DD`

Lists the intake events due on `date`, grouped by slot. A missing or invalid `date` gives `400` with a message under `date`. Reading never changes a state and sends no push, email or other message.

- `groups`: a list of `{slot, intakes}`. `slot` is the `schedule` text the intervention carries in its protocol version snapshot; intakes whose snapshot has none are in the last group with `slot` empty. Groups and rows are in a fixed order, so two calls return identical JSON. The query count does not depend on the number of events.
- Each intake has `id`, `protocol`, `intervention_key`, `intervention` (name), `occurrence_index`, `dose` (`amount`, `unit`, `basis` (default `absolute`), `provenance` and `provenance_source` exactly as in the snapshot; empty text when the snapshot has none, never a default. A `per_body_weight` dose also has `absolute_dose: null`: no absolute dose is derived from it), `slot` and `state` (`null` while pending).
- `reminders`: one entry per due event whose `state` is `null`, with `event_id`, `intervention`, `slot` and a plain `message`. They are shown in the app only.

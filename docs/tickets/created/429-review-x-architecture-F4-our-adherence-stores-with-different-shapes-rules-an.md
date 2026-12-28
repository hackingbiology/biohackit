# [review] Four adherence stores with different shapes, rules and verbs

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence:
  - Intakes: rows are created pending, `state` null, with `state_set_by` and an entered amount
    (`backend/protocols/models.py:204-264`); marked with `POST .../state/`
    (`backend/protocols/daily_log_urls.py:9`); a state cannot be cleared
    (`backend/protocols/intake.py:101-102`).
  - Therapy sessions: rows are created pending, but only when the user asks for a date window
    (`backend/protocols/therapy_views.py:161-166`; `docs/QUESTIONS.md:509`, Q377 (b): "a therapy
    whose sessions were not created shows nothing"); marked with `POST`
    (`backend/protocols/urls.py:11-14`); no clear (`frontend/src/lib/therapies.ts:174`).
  - Exercise sessions: computed on read from the current profile; a row exists only once marked;
    no `state_set_by`; a note; `PUT` and `DELETE` on a composite key
    (`backend/protocols/models.py:648-684`, `backend/protocols/exercise.py:99-112`, `:141-160`,
    `backend/protocols/urls.py:24-27`).
  - Nutrition: one row per marked day, two other state names, no actor; `PUT` and `DELETE` by date
    (`backend/protocols/models.py:542-582`, `backend/protocols/urls.py:17-20`).
  - The Today list has to carry the difference to the client: `id` for two kinds and `key` for the
    third, a `mark_url` per item, and the client picks the verb by kind
    (`backend/protocols/today.py:33`, `:47`, `:61`; `frontend/src/lib/today.ts:72-74`).
  - The plan behind each store is versioned differently: protocol versions
    (`backend/protocols/services.py:126-158`); a therapy has no update, end or delete
    (`backend/protocols/models.py:374-389`, `backend/protocols/therapy_views.py:131-133`,
    `docs/QUESTIONS.md:482`, Q204); the nutrition plan and the exercise profile are overwritten in
    place with no history (`backend/protocols/nutrition.py:114-124`,
    `backend/protocols/exercise.py:80-83`). Because exercise sessions are derived from the current
    profile, changing the cadence changes which unmarked past sessions were "due".
  - Every mark is an unconditional overwrite stamped with the server's arrival time, and the body
    accepts no client time or expected previous state (`backend/protocols/intake.py:104-109`,
    `backend/protocols/daily_log_views.py:70-72`). The mobile spec queues marks made offline and
    requires a conflict with a state stored in the meantime to be shown, never overwritten
    (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:51-60`).
- Why it matters: M05 must "compute daily and cumulative adherence"
  (`openspec/specs/daily-log-and-adherence/spec.md:17-23`) and analytics weight contributions by
  it (`openspec/specs/analytics-and-open-data/spec.md:29-34`). A percentage needs one rule for
  the denominator. Today the denominator is "rows the user generated" for therapies, "whatever the
  current cadence says" for exercise, and undefined for intakes. Past adherence is not
  reproducible when a plan changes.
- Suggested fix: one occurrence model for everything that can be due: source item id and plan
  version, due date, index, state, actor, time, note, entered amount. One rule for
  materialisation (computing due occurrences from an effective-dated plan and storing only the
  marks is the simpler one). One REST shape for marking and clearing, with the time of the
  user's action and a precondition (the state the client last saw) so that an offline queue can
  detect a conflict. Plans of every kind get effective dating (F6).

Source: docs/audit/2026-12-27/cross/architecture.md

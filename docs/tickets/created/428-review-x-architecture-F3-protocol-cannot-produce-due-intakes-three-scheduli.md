# [review] A protocol cannot produce due intakes: three scheduling representations, none connected

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence:
  - `generate_intake_events` takes the cadence as an argument
    (`backend/protocols/intake.py:26-33`); no stored intervention has a cadence. Its only callers
    are tests (for example `backend/tests/test_intake_events.py:42`,
    `backend/tests/test_today_api.py:79`). No URL, job, signal or loader creates an `IntakeEvent`.
  - `allocate` (`backend/protocols/allocation.py:288`) is called only by
    `backend/tests/test_intake_allocation.py`. It needs a `substance_id` per intake
    (`backend/protocols/allocation.py:36-39`) and slots with meal flags, which a snapshot does not
    have: `docs/QUESTIONS.md:415` (Q162, "`allocate` is not called by the read path").
    `IntakeConstraint` rows point at substances (`backend/protocols/models.py:279-288`) that no
    intake can be matched to.
  - Three unconnected representations of "when": the free-text `schedule` of an intervention,
    used as the slot label (`backend/protocols/facets.py:172`,
    `backend/protocols/daily_schedule.py:44`); the protocol-level `cycles`
    (`backend/protocols/facets.py:204-211`); the typed `Cadence` with three modes
    (`backend/core/cadence.py:15-18`), which cannot express a day-of-cycle pattern such as the
    pulsed example of `openspec/specs/domain-model/spec.md:41-44`. A fourth, `cycle_schema`, is on
    the unused stub (`backend/core/models.py:30-35`).
  - Because a cycle cannot say which item it belongs to, the public view shows cycles and goals
    (`backend/protocols/publication.py:166-167`) but a fork does not copy them
    (`backend/protocols/forking.py:48-58`; `docs/QUESTIONS.md:364`, Q137: "cycles may point at
    withheld items").
  - The delta requirement "Intake cadence is typed" says the system SHALL store the cadence of
    each intake (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/pills-management/spec.md:3-4`);
    the task is ticked with the value type only
    (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:8-9`).
  - The demo loader cannot show it either: `docs/QUESTIONS.md:679` (Q1447), `:675` (Q1445: demo
    protocols stay drafts, which have no version).
- Why it matters: the daily log, adherence percentages, reminders, restock projection and the
  definition of done ("a feature with no demo data that shows it is not done",
  `docs/ROADMAP.md:50-53`) all start from due intakes.
- Suggested fix: store one typed schedule per intervention item (cadence, cycle, slot or meal
  relation, start and end), remove the other representations, and decide in F4 whether due
  events are computed on read or stored.

Source: docs/audit/2026-12-27/cross/architecture.md

# M05 design — daily log, adherence, measurement planning (DRAFT)

> Static draft of 2026-12-27: repository files were read, nothing was run. Evidence is cited as repo-relative `path:line`.
> Companion files: `proposal.md` (why, what, impact, out of scope), `tasks.md`, `specs/*/spec.md`, `QUESTIONS.md` (the ids `M05-Q…` used below).
> No clinical or statistical number is written here. Every number in this file is either quoted from a repository file with its path, or is plain calendar arithmetic (a day has 24 hours, a week has 7 days).

## 1. Context and constraints

Frozen rules that shape every decision below (`docs/ROADMAP.md:6-22`, `openspec/project.md:11-30`):

- OpenSpec first; AGPL-3.0; WCAG 2.2 AA; mobile-first; languages EN first, IT and ZH next.
- No invented data. A reference value enters only as a row with a cited source. "The LLM writes words, never numbers."
- One process, one data directory, SQLite by default, no broker and no extra service (`docs/ROADMAP.md:21`). A personal desktop is not always switched on, so nothing may depend on a job that runs at a given hour.
- A feature is done only when the coherent demo data show it: the same three personas on one timeline (`docs/ROADMAP.md:50-53`).
- The platform describes and never prescribes (`openspec/project.md:23`).
- It fails loudly and stops instead of guessing (`openspec/project.md:26`).

What M05 can build on (all read in the code):

| Need | Exists | Where |
|---|---|---|
| Immutable protocol versions, each snapshot holding the state and the four facets | yes | `backend/protocols/services.py:31`, `:46-47`, `:126-158`; `backend/protocols/models.py:116-134` |
| Protocol dates `in_effect_since` and `tracked_since` | yes | `backend/protocols/models.py:85-86`; `backend/protocols/services.py:313-315` |
| Start date of an unbroken run of an intervention | yes | `backend/protocols/omop.py:43-70` |
| Typed cadence and due dates | yes | `backend/core/cadence.py:32-126` |
| Intake event with state, actor, time, entered amount | yes | `backend/protocols/models.py:204-264` |
| The only write path for an intake state | yes | `backend/protocols/intake.py:91-110` |
| Sessions computed on read, a row stored only when marked (exercise) | yes | `backend/protocols/exercise.py:99-160`, `:187-214` |
| Day bounds for a log entry | yes | `backend/protocols/nutrition.py:44-47`, `:132-142` |
| Cited reference rows with a mandatory source | yes | `backend/terminology/models.py:15-44` |
| A cited panel model with nothing seeded, computed on read | yes | `backend/core/models.py:553-572`; `backend/core/completeness.py:65-72` |
| Newest result date per analyte, excluding disputed and retracted | yes | `backend/core/completeness.py:21-37`; `backend/core/phenoage_binding.py:44-46` |
| Analyte category (blood, body composition, microbiome; empty means blood) | yes | `backend/core/models.py:48-51`, `:65-68` |
| Product ingredients that name catalog substances | yes | `backend/substances/models.py:283-311` |
| Seed loader for cited reference rows | yes | `backend/terminology/seed_loader.py`; `backend/terminology/seed/README.md` |
| A link from an intervention to a catalog substance | no | `backend/protocols/facets.py:164-186` |
| A typed cadence, a phase on an intervention | no | same |
| A safety marker or safety rule on a substance | no | `backend/substances/models.py:19-41` |
| Any planner model, any adherence figure, any wellness model | no | no match under `backend/` |

## 2. Decisions, with the alternatives considered

Each decision is a default. The question that lets Fabio reverse it is named.

### D1 — What is due is computed from the protocol versions

**Decision.** A pure function returns the intakes due for an owner in a date range. Its only inputs are the stored protocol versions (immutable), the protocol's two dates, and the typed cadence of each intervention. It writes nothing.

**Why.** (1) Reproducibility: the denominator of every adherence figure must be the same next year as today; versions cannot change, so the function cannot drift. (2) The self-contained runtime: a figure must not depend on whether the process was running on a given night. (3) It is the rule exercise sessions already follow (`backend/protocols/exercise.py:99-112`; Q479, `docs/QUESTIONS.md:527`).

**Alternatives.**
- *Rows created by a nightly job and at each protocol change.* Rejected: needs a recurring job and a catch-up rule after the process was off; a missing run silently shrinks the denominator.
- *Rows created when a day is first read.* Rejected: a `GET` would write, against "Reading writes nothing and sets no state" (`backend/protocols/today.py:6`; `docs/api-daily-log.md:15`), and a day nobody opened would have no due intake at all.
- *Keep `generate_intake_events` and call it from a button*, as therapy sessions do (`backend/protocols/therapy_views.py:165`). Rejected for intakes: a user with dozens of daily intakes should not have to "create" their days.

Question: M05-Q1.

### D2 — Only marks are stored

**Decision.** An `IntakeEvent` row is created the first time the owner marks an occurrence, through the existing write path `set_intake_state` (`backend/protocols/intake.py:91-110`). The row is found by its natural key, which the model already enforces as unique: version, intervention key, due date, occurrence index (`backend/protocols/models.py:239-243`). Clearing a mark deletes the row. A pending occurrence has no row.

- The model keeps its columns. A stored row without a state (the M04 form of "pending") is still valid and is read as pending.
- `generate_intake_events` (`backend/protocols/intake.py:26-62`) has no production caller today and gets none; the tests that use it are rewritten to declare a typed cadence in the protocol (task d3).
- The existing route `POST /api/daily-log/intakes/<id>/state/` keeps working for rows that exist.

**Alternatives.** Keeping pending rows next to the computed list (two sources of truth for "due") was rejected: the two could disagree and nobody could say which one is right.

Question: M05-Q1. Spec text to edit in the same commit: `openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/daily-log-and-adherence/spec.md:8`.

### D3 — Optional typed keys on protocol items

**Decision.** `backend/protocols/facets.py` accepts new optional keys, each written only when set, so that a stored item without them stays identical (the pattern of `_posology`, `backend/protocols/facets.py:94-116`).

On an intervention (`backend/protocols/facets.py:164-186`):

| Key | Value | Rule |
|---|---|---|
| `cadence` | the typed cadence: `mode`, `times_per_day`, `days_of_week`, `interval_days` | validated and stored in canonical form by `Cadence.from_dict(...).to_dict()` (`backend/core/cadence.py:65-90`) |
| `cadence_start` | a date `YYYY-MM-DD` | only with `cadence`; the day an interval counts from; when absent, the start of the intervention's run (D4) |
| `substance_id` | id of a catalog substance | must exist; checked on save like `check_products` (`backend/protocols/services.py:169-179`) |
| `phase` | `initiation`, `titration` or `maintenance` | a closed list; never derived |

On a measure (`backend/protocols/facets.py:214-225`):

| Key | Value | Rule |
|---|---|---|
| `interval_days` | a whole number of days, at least 1, at most `MAX_WINDOW_DAYS` (`backend/core/cadence.py:19`) | the owner's own cadence for that marker; never filled in |
| `optional` | `true` | an optional deep-dive; written only when true |

Consequences in the same task (c2): the diff lists the new keys (`backend/protocols/diffing.py:8-9`, `:34-56`); a fork keeps `cadence` and `substance_id` and drops `phase` and `cadence_start`, because the person who copies a protocol starts their own phase on their own day (`backend/protocols/forking.py:40-59`); the public view shows `cadence`, `phase` and `substance_id` and hides `cadence_start` (`backend/protocols/publication.py`, function `_public_item`).

The free-text `schedule` stays as it is and keeps naming the slot (Q162, `docs/QUESTIONS.md:415`). Nothing is parsed out of it.

**Alternatives.**
- *A stored id per intervention and separate tables for cadence and phase.* Cleaner in theory, but a version is an immutable JSON snapshot and every reader uses the position as key (Q160, `docs/QUESTIONS.md:411`). Rejected for this change; it belongs to the architectural re-analysis (`docs/ROADMAP.md:55-58`).
- *Parse the free-text schedule.* Rejected: guessing.
- *Link by name.* Rejected: see D8 and M05-Q2.

Questions: M05-Q2, M05-Q3, M05-Q4, M05-Q24.

### D4 — One protocol timeline

**Decision.** A new pure module `backend/protocols/timeline.py` holds the rules about time. Everything else calls it.

- **Effective day of a version.** For version 1: the protocol's `in_effect_since` when it is set and not later than the UTC date of the version's creation; otherwise that UTC date. For a later version: the UTC date of its creation. This is the rule `_start_date` already applies (`backend/protocols/omop.py:65-70`).
- **Version in effect on a day.** The version with the highest number whose effective day is on or before that day. Two versions on one day: the later one rules the whole day. A Draft has no version (`backend/protocols/services.py:250-254`).
- **Active day.** A day on which the version in effect has state `active`. A `paused` or `completed` version makes the day not active (`backend/protocols/models.py:50-54`).
- **First tracked day.** `Protocol.tracked_since` (`backend/protocols/models.py:86`). Nothing is due and nothing accrues before it.
- **Run start of an item.** The existing `_start_date`, moved here unchanged and imported back by `omop.py` (one definition).
- **Exposure start of a substance.** New: walking back through the versions, the effective day of the first version of the unbroken stretch in which an intervention with the same `substance_id` (or, for an unlinked one, the same name after `normalise_name`, `backend/substances/models.py:68-70`) is present. Unlike the run start it does not restart when only the dose, the cadence or the phase changes.
- **Active days of an intervention.** The number of active days from its exposure start to the stated day. This is the "active for 94 days" of the Overdue sentence.

M03's open task "measurements bound to the version in effect on their date" (`openspec/changes/m03-interventions-protocols/tasks.md:29`) uses `version_on` from this module; the binding itself stays in that task.

**Limit.** Days are UTC dates of creation; a person far from UTC who edits near midnight gets a boundary one day off. Question: M05-Q6.

**Alternatives.** A stored "effective date" on each version (exact, but a migration of an immutable model and a new field in every protocol write), and a profile time zone (needed for server-sent reminders anyway). Both are left to the answer of M05-Q6.

### D5 — Adherence: counts first, one fraction

**Decision.** For one kind of event and a period:

```
due          number of due events                       (source depends on the kind, see below)
done, partial, skipped, missed                          stored marks, by state
marked       done + partial + skipped + missed
not_marked   due events that have no mark
fraction     done / marked          absent when marked = 0
percent      fraction as a whole number, rounded half up, for display only
```

- An event that is not marked is in no state and is never counted as taken or missed (Q150, `docs/QUESTIONS.md:391`). It is reported in `not_marked`.
- A mark made before a same-day plan change (D2, M05-Q19) counts among the marked events and is also reported in `marked_outside_plan`.
- No threshold, no weight for `partial`, no minimum number of marks. The four counts are always returned with the fraction, and the page always shows them.
- The figure is never stored. It is computed from versions and marks each time.

Where `due` comes from, by kind:

| Kind | Due events | Limit that the answer states |
|---|---|---|
| intake | the pure function of D1 | none |
| therapy session | the stored sessions (`backend/protocols/therapy_schedule.py:43-53`) | "only created sessions are counted" (Q377) |
| exercise session | the present profile (`backend/protocols/exercise.py:99-112`) | "according to the present plan": no earlier profile is kept (Q476) |
| nutrition day | not given | only logged days are counted; no earlier plan is kept (Q453, Q451) |

Kinds are never added together. The adherence that qualifies a protocol's results is the intake adherence of that protocol and period.

**Alternatives.** `done` over all due events (punishes not logging, contradicts Q150); a weight for `partial` (an invented number); one figure across kinds (weights again). Questions: M05-Q5, M05-Q15, M05-Q16, M05-Q22.

### D6 — Wellness check

**Decision.** One row per owner and day. Mood, energy and sleep quality are whole numbers on the 1 to 5 scale of the main spec (`openspec/specs/daily-log-and-adherence/spec.md:26`); the sleep duration is stored in whole minutes (0 to the minutes of one day) for the night that ended on that day; the note is free text of at most `MAX_NOTE` characters (`backend/protocols/nutrition.py:43`). Every part is optional; a row with no part is refused. `PUT` replaces the day, `DELETE` removes it, as for a nutrition day (`backend/protocols/nutrition.py:156-189`). The day bounds are those of `_check_day` (`backend/protocols/nutrition.py:132-142`).

**Why minutes.** "Sleep hours" as a decimal would force a rounding step ("7 h 20 min" has no exact decimal). Minutes are exact; the page asks for hours and minutes.

**Alternatives.** Several checks a day (not asked by the spec); a slider (worse by keyboard and touch than five labelled choices); a published questionnaire (licence unknown, not scanned). Question: M05-Q7.

### D7 — Reminders stay in the app

**Decision.** As decided for M04 (Q144, `docs/QUESTIONS.md:378`). The Today read gains items of kind `measurement` and `appointment` and a `summary` with the number of pending items of each kind. The read stays where it is (`backend/protocols/today.py`, route `backend/protocols/daily_log_urls.py:7`). It gets a small registry of item providers, in the style of the jobs registry (`backend/jobs/registry.py:31-35`): the app `planning` registers a provider when it is loaded, so `protocols` never imports `planning`. M11 can register restock reminders the same way. Until then the summary has no restock key, and the scenario `daily-log-and-adherence::measurement-and-restock-reminders` stays untagged (the measurement half is covered by the new scenarios).

**Alternative.** Moving the Today read to a new app that imports both `protocols` and `planning`. Rejected: it moves a shipped route and its contract entry for no gain.

The payload of a future push message needs only a number and a link (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:69-78`); the `summary` gives that number.

### D8 — The safety rule lives in the substance catalog

**Decision.** One model, `substances.SafetyRule`: substance, analyte, stated reason, an interval in days for initiation and titration, one for maintenance, an optional "not before" number of days, a cited source, and the review fields of D9. M08 adds the alert part ("threshold W") to the same model. Only approved rows are used. None is seeded.

**Why here.** The domain model has one entity (`docs/hackingbiology-project-spec.md:156`); the catalog requirement asks for "associated safety markers" per substance (`openspec/specs/interventions-and-catalog/spec.md:38-43`), left out of M03 (`openspec/changes/m03-interventions-protocols/tasks.md:9`); and the dependency stays one-way: `planning` reads `substances`, and so will M08.

**Linking.** An intervention is linked to the substance named by its `substance_id` and to every ingredient substance of the product named by its `product_id`. No link is made by matching names. An unlinked intervention of a version in effect is listed as "not checked against safety rules" (D15).

**Alternatives.** A `MonitoringRule` in the planning app with a second `SafetyRule` in M08 (two entities for one idea, and a cycle when M08's alerts want the cadence); waiting for M08 with a demo stub (the safety part is the reason the planner exists). Question: M05-Q25, M05-Q8.

### D9 — Reference rows are cited and approved

**Decision.** `SafetyRule`, `SafetyCoreItem` and `PreAnalyticRequirement` share an abstract base `ReviewedSourcedModel` (in `backend/terminology/models.py`, next to `SourcedModel`, `:33-44`):

- `source`: mandatory, a `terminology.Source` (name, version, licence, URL, retrieval date; `backend/terminology/models.py:15-30`);
- `origin`: `curator` or `ai_proposal`;
- `status`: `proposed`, `approved` or `retired`;
- `approved_by` (a staff account, kept as a link that becomes empty if the account is erased), `approved_by_name` (a copy of the name, so the approval stays readable) and `approved_at`;
- `note`: the curator's remark, for example on sources that disagree.

A row is used only with status `approved`. A proposal changes nothing (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:16-29`). Rows enter as proposals through the seed loader (`manage.py seed_reference`, new row kinds) and are approved in the Django admin or by an operator command that takes the curator's name. There is at most one row that is not retired for a substance and an analyte, for a Safety Core analyte, and for an analyte, kind and substance of a requirement.

This differs on purpose from the synonym rule, where an approval lapses when the reviewer's account is erased (Q123, `docs/QUESTIONS.md:336`): a safety rule that vanished with an account would silently lower surveillance.

**Alternatives.** A curator role and a review page (M08); two approvals; rules owned by each user (a rule a beginner types for themselves is not a safety net). Questions: M05-Q9, M05-Q17.

### D10 — The plan is computed, never stored

**Decision.** The panel, the reasons, the due dates, the statuses, the Overdue days and the proposed draws are computed on each read for a stated day (`as_of`), by pure functions in `backend/planning/engine.py` that receive plain data loaded by `backend/planning/selectors.py`. Nothing computed is stored. Only two things are stored for an owner: appointments and settings. This is how completeness already works (`backend/core/completeness.py:1-8`).

**Why.** A stored plan would have to be recomputed on every protocol change, every result, every rule approval and every day; a missed recomputation would show a stale safety status. Computing is cheap: the number of analytes is bounded by the measures of the active protocols (at most `MAX_ITEMS` per facet, `backend/protocols/facets.py:13`) and by the approved rows.

**The stated day.** The app sends `as_of`; the server accepts it within one day of its own date, like every other day of the daily log (Q454). With no `as_of` the server date is used.

### D11 — Requirements, due dates, statuses

The engine first builds *requirements* (one reason to measure one analyte), then merges them into one *plan item* per analyte.

**Requirements and where they come from.**

| Type | From | Applies when | Start day | Interval | Safety signal |
|---|---|---|---|---|---|
| `safety_core` | approved `SafetyCoreItem` | the owner has a protocol whose version in effect is active or paused | the latest of: the earliest first tracked day among those protocols; the day the item was approved | the item's interval, if any | yes |
| `substance_safety` | approved `SafetyRule` of a substance linked to an intervention of such a version | same, per protocol | the latest of: the exposure start of the substance (D4); the protocol's first tracked day; the day the rule was approved | by phase, see below | yes |
| `declared` | a measure of such a version with purpose `efficacy` or `safety` | same | the later of the first tracked day and the effective day of the first version of the unbroken stretch that holds that measure | the owner's `interval_days`, if any | `safety`: yes; `efficacy`: no |
| `baseline` | a measure with purpose `baseline` | same | as `declared` | none: asked once | no (M08 owns the baseline gate) |
| `deep_dive` | a measure with `optional: true` | same | as `declared` | the owner's `interval_days`, if any | no |
| a registered source | D14 | given by the source | given | none: fixed dates | given by the source |

**Interval by phase** for a `substance_safety` requirement:

| Declared phase | Interval used | If that interval is empty |
|---|---|---|
| `initiation` or `titration` | the rule's interval for initiation and titration | no due date; gap "no cited cadence for this phase" |
| `maintenance` | the rule's maintenance interval | no due date; same gap |
| not declared | the shorter of the stored intervals | no due date if both are empty; gap "phase not declared" in every case |

No interval is ever taken from the other phase. A constraint on the rule (initiation interval not longer than maintenance interval) makes the main-spec scenario "Titration cadence" true by construction.

**Last valid result of an analyte.** The newest lab result of the owner for that analyte that is not `disputed` or `retracted`. Its date is the collection date; else, for a get-based import, the entry date kept with the result (`backend/core/models.py:477`); else the report date. A result with none of the three sets no date; the plan lists "an undated result exists". Question: M05-Q23.

**Due date of a requirement with an interval.**

```
base = last result date + interval      if a dated valid result exists
base = start day                        otherwise
due  = the later of base and start day
due  = the later of due and (run start + not_before_days)     only when the rule gives not_before_days
```

So a marker never measured is due on the day the reason began to apply (it asks for a first value); an old result leads to the same; a recent result moves the due date forward. Nothing is due before the first tracked day, so a protocol imported as already running is "due now" on its first day, not "overdue by years". Nothing is due before its rule was approved either: Overdue measures lateness against what the platform asked, so approving a rule never makes a whole population overdue on the same morning. Question: M05-Q10.

Why the start day is the *exposure* start and not the run start: the run restarts at every change of the item (a dose step, a phase change) and at every resume (`backend/protocols/omop.py:46-51`). With the run start, a marker never measured would be "due today" again after each titration step and would never become overdue. The exposure start moves only when the substance leaves the protocol. The run start is used for one thing only: `not_before_days`, which counts from the day the present dose and phase began.

**A `baseline` requirement** is `met` when any valid result exists, otherwise `due`; it never accrues Overdue days in M05.

**Overdue days of a requirement** on the stated day: the number of days after the due date, up to and including the stated day, on which the responsible protocol was active (D4). For `safety_core`: the days on which at least one protocol of the owner was active. If the responsible protocol is paused on the stated day the requirement is `paused` and its count stands still (`openspec/specs/measurement-planning/spec.md:40-42`; `openspec/specs/protocols/spec.md:87-90`). After a resume the count goes on from where it stood: a pause stops the clock, it does not forgive what was already late.

**The plan item of an analyte** carries every requirement as a reason. Its status is the first that applies:

| Status | When |
|---|---|
| `overdue` | a requirement that is not paused has at least one Overdue day; the item shows the largest count and names every such requirement |
| `due` | a requirement that is not paused is due on the stated day |
| `upcoming` | the earliest due date of the requirements that are not paused is after the stated day (with `in_days`) |
| `paused` | every requirement with a due date belongs to a paused protocol |
| `met` | only one-time requirements, all met |
| `not_schedulable` | no requirement has a due date |

`safety_signal` is true when a requirement that makes the item `overdue` is a safety one. An item whose only late requirements are `efficacy` or `deep_dive` is shown as "past its planned date", never as Overdue.

**The sentence.** Every sentence is a code with parameters and an English text (D16). For an overdue safety rule the code is `overdue_substance` with the intervention name, its active days, the analyte name and the Overdue days: the template of the main spec, "rapamycin active for 94 days, liver panel overdue by 34" (`openspec/specs/measurement-planning/spec.md:37`). The variant for a marker never measured says "no result recorded". The sentence names what is not measured and since when. It contains no verb that tells the person to take, stop or change anything; escalation is M08.

### D12 — Pooling

**Decision.** Proposed draws are computed from the plan items that have a due date, are not `met`, and are not already in an open appointment.

1. Group by collection type: the analyte's category, with empty read as blood (`backend/core/models.py:65-68`).
2. For each item take its *window*: from the latest of (the stated day, the due date minus the horizon, the "not before" day if any) to the latest of (the due date, the stated day).
3. Sort by the end of the window, then by LOINC code. Open a draw on the end of the first window. Add every later item whose window contains that day and whose requirements can hold together with those already in the draw. An item that is left out only because of its requirements is recorded with the two requirements that clash. Repeat with what is left.

Properties, each one a test:

- The draw day is the earliest due date of its items (or the stated day when that date is past). No item is moved after its due date.
- With no requirement clash the number of draws is the smallest possible for the horizon: this is the classic "pierce the intervals at the earliest right end" method.
- Same input, same output: the order is total.
- Horizon zero pools only items due on the same day.

**Pre-analytic compatibility** uses only what can be evaluated: `fasting required` clashes with `must not be fasting`; two time-of-day windows clash when they do not overlap. A wash-out never clashes (the draw shows each one, with the largest number of days per substance). A plain instruction is shown and never evaluated. The fasting hours shown for a draw are the largest minimum among its requirements.

**Why not a solver.** No solver is installed (Q140, `docs/QUESTIONS.md:370`), and the problem is small and one-dimensional once requirements are compatible. The main spec's word "set-cover" is met by the interval method; if Fabio approves a solver later, the same tests judge it.

**Alternatives.** A fixed product horizon (a number somebody must choose; M05-Q11); pooling across collection types (a blood draw cannot include a DEXA scan); moving a test later to save a draw (creates Overdue: rejected).

### D13 — Appointments and the lab request

**Decision.**
- An appointment has a day, an optional time, an optional place (free text), an optional note and a set of analytes of one collection type. It is created from a proposed draw (the form is pre-filled) or from scratch.
- It is *open*, *done* or *cancelled*. Done means "a lab report is linked". The link is made explicitly: the appointment page opens the lab entry or import page with the appointment's id, and after the report is stored the app calls the close route; or the owner links a stored report later. A report with the same date never closes an appointment by itself (get-based imports have no collection time at all, Q101, `docs/QUESTIONS.md:292`). The link is `SET_NULL`: if the report is deleted (an import rolled back, `backend/core/views.py:345-356`), the appointment is open again.
- The plan never reads the state of an appointment to decide a due date. Results do (D11). An open appointment only removes its analytes from the proposed draws and is shown on the calendar.
- A date later than the due date of one of its analytes is accepted and answered with the list of those analytes.
- The lab request is a page, not a stored object: analyte name, LOINC code, the approved requirements with their sources, the date. It names no laboratory, brand or price and carries one sentence saying it is a personal list, not a prescription or referral. It prints from the browser.

**Alternatives.** Closing by date match (a guess); a server-made PDF (a new dependency; M05-Q18); a change to the M02 report routes so that they take an appointment id (couples two modules for one click; the two-call flow keeps M02 untouched).

### D14 — Views and the plan-source interface

**Decision.**
- Three views of the same data: a table (default, and the accessible equivalent), a calendar shown by month or by week, a year view. A filter by type and by status applies to all three and is kept in the address (`?type=…&status=…`), so it survives a change of view and can be bookmarked.
- The week form of the calendar is "the weekly plan" that `exercise-reporting` and `pills-management` name (`openspec/specs/exercise-reporting/spec.md:35-37`, `openspec/specs/pills-management/spec.md:51-54`). It uses the same route as the month with a range of seven days.
- The calendar also shows the daily schedule that four other capabilities asked for: the number of intakes due (a number and a link to the day, never a list: a regimen can hold more than a hundred intakes a day, `openspec/specs/pills-management/spec.md:40-46`), therapy sessions by type, exercise sessions by kind, and the declared eating window.
- The year view shows measurement items only (next due dates, projected later dates, draws, appointments, items of registered sources).
- **Plan sources.** `backend/planning/sources.py` holds a small registry, in the style of the jobs registry (`backend/jobs/registry.py:31-35`): a module registers a function that returns dated items for an owner and a date range. M06 registers the Study timepoints. M05 ships the registry, the overlay, and a test source.

**Alternatives.** A separate day view (the Today page and the per-day pages already are the day view); a calendar file export (`.ics`: no requirement asks for it, `docs/ecosystem/m04-pills-therapeutics-nutrition-exercise.md:63`).

### D15 — Gaps are shown first

**Decision.** The plan answer has a `gaps` list that the pages render above everything else:

| Gap code | Meaning |
|---|---|
| `no_reference_rows` | no Safety Core item and no safety rule is approved on this instance: the plan is not a safety check |
| `intervention_not_linked` | an active intervention is linked to no catalog substance |
| `phase_not_declared` | an intervention with a safety rule has no declared phase |
| `no_cited_cadence` | a rule or core item gives no interval for the case |
| `no_declared_cadence` | a declared measure has no `interval_days` |
| `unknown_code` | a declared measure's LOINC code is not in the analyte registry |
| `undated_result` | the only valid result of an analyte has no date |
| `intervention_not_scheduled` | (daily log) an active intervention has no typed cadence |

A plan with gaps never shows a summary such as "everything is on time".

### D16 — Sentences are code and parameters

**Decision.** Every sentence the engine produces (a reason, a status, an Overdue sentence, a gap, a pooling split) is returned as `{code, params, text}`: `text` is English for API readers; the app builds the shown sentence from `code` and `params` with the template of the page's language. Templates take whole sentences with named places (no string joining) and use the plural rules of the language. Numbers and dates are formatted by the browser's `Intl` functions.

This avoids the situation M02 recorded, where an English sentence from the API cannot be translated (Q2223, `docs/QUESTIONS.md:899`). The existing M04 reminder messages (`backend/protocols/daily_schedule.py:62-68`) stay as they are; the new Today items use the new form.

### D17 — Two new apps, no new dependency

**Decision.**

```
backend/dailylog/    wellness check, adherence, history                        imports protocols
backend/planning/    Safety Core items, requirements, engine, appointments,    imports protocols, substances, core, terminology
                     settings, calendar, plan sources, Today provider
backend/substances/  + SafetyRule                                              imports terminology, core (by name)
backend/protocols/   + timeline.py, due.py, new facet keys, natural-key mark,  imports core, substances (as today)
                     Today provider registry
```

The direction is one-way: `dailylog → protocols → core`, `planning → protocols`, `planning → substances`. `protocols` never imports `planning` or `dailylog`; `planning` adds its Today items through the registry of D7. Both new apps are added to the strict typing list (Q41, `docs/QUESTIONS.md:127`). No package is added to `backend/pyproject.toml` or `frontend/package.json`: the calendar is a plain HTML table, the engine is standard-library Python.

**Alternatives.** Everything in `protocols` (its model file is already 684 lines and mixes M03 and M04); one app `m05` (the two capabilities have different readers: M06 and M12 need adherence, M08 needs the planner).

### D18 — Bounds reuse existing constants

No new number is chosen where one exists.

| Bound | Value | Source |
|---|---|---|
| A list read by day (history, calendar month) | at most 31 days | `MAX_RANGE_DAYS`, `backend/protocols/therapy_schedule.py:22` |
| A mark or a wellness check | from 366 days back to one day ahead | `ADHERENCE_PAST_DAYS`, `ADHERENCE_AHEAD_DAYS`, `backend/protocols/nutrition.py:44-47` |
| A series read, the year view, the horizon, the lead time, a declared interval | at most 366 days | `MAX_WINDOW_DAYS`, `backend/core/cadence.py:19` |
| A note | at most 500 characters | `MAX_NOTE`, `backend/protocols/nutrition.py:43` |
| A place | at most 200 characters | the length of a laboratory name, `backend/core/models.py:232` |
| Each new rate scope | 60 a minute | the existing scopes, `backend/biohackit/settings.py:252-266` |
| Stored appointments per user | a cap chosen in task i3 and recorded as a question | as Q211, `backend/protocols/therapy.py:46-50` |

All are engineering defaults (M05-Q20).

### D19 — What this change does not decide

Stated so that nobody reads a decision into silence: no threshold for "low adherence"; no rule for combining kinds; no default horizon other than zero; no Safety Core list; no cadence; no mapping to FHIR or OMOP; no public visibility of anything (M05-Q21); no time zone.

## 3. Data model

### 3.1 `protocols` (existing app)

No new model and no new column. Changes:

- Facet keys of D3 in `backend/protocols/facets.py`.
- Two indexes, one migration: `IntakeEvent (owner, due_date)` and `TherapySessionEvent (owner, due_date)`. Both tables are read by owner and day (`backend/protocols/daily_schedule.py:73-75`, `backend/protocols/therapy_schedule.py:49`) and have only their unique constraint today (`backend/protocols/models.py:237-264`, `:440-462`).
- A demo-only service `backdate_tracking(protocol, day)` that refuses to run unless demo mode is on (`backend/biohackit/settings.py:160`); see section 9.

### 3.2 `terminology` (existing app)

`ReviewedSourcedModel` (abstract, extends `SourcedModel`):

| Field | Type | Constraint |
|---|---|---|
| `source` | FK `Source`, PROTECT | not null (inherited, `backend/terminology/models.py:36`) |
| `origin` | text, `curator` or `ai_proposal` | closed list |
| `status` | text, `proposed`, `approved` or `retired` | closed list; default `proposed` |
| `approved_by` | FK user, SET_NULL | may be empty |
| `approved_by_name` | text, at most 200 | not blank when `approved` |
| `approved_at` | date and time | not null when `approved` |
| `note` | text | may be blank |
| `created_at` | date and time | set on creation |

One approval function is the only code that sets `approved`; it needs a staff account or the operator command.

### 3.3 `substances` (existing app)

`SafetyRule(ReviewedSourcedModel)`:

| Field | Type | Constraint |
|---|---|---|
| `substance` | FK `Substance`, PROTECT | |
| `biomarker` | FK `core.Biomarker`, PROTECT | |
| `reason` | text, at most 500 | not blank; the stated reason in plain words, from the source |
| `interval_days_initiation` | positive whole number | may be empty |
| `interval_days_maintenance` | positive whole number | may be empty |
| `not_before_days` | positive whole number | may be empty |

Constraints: at most one row that is not `retired` for a substance and a biomarker (a conditional unique constraint, portable through the ORM); when both intervals are set, initiation is not longer than maintenance; an empty interval is allowed and means "the source gives none". M08 adds its own fields later; nothing here names a threshold.

### 3.4 `planning` (new app)

`SafetyCoreItem(ReviewedSourcedModel)`:

| Field | Type | Constraint |
|---|---|---|
| `biomarker` | FK `core.Biomarker`, PROTECT | at most one row that is not `retired` |
| `reason` | text, at most 500 | not blank |
| `interval_days` | positive whole number | may be empty |

`PreAnalyticRequirement(ReviewedSourcedModel)`:

| Field | Type | Used by kind |
|---|---|---|
| `biomarker` | FK `core.Biomarker`, PROTECT | all |
| `kind` | `fasting`, `time_of_day`, `washout` or `instruction` | all |
| `fasting_state` | `required` or `not_fasting` | `fasting` only |
| `min_hours` | positive whole number, may be empty | `fasting` only |
| `window_start`, `window_end` | time of day | `time_of_day` only; both set and different |
| `substance` | FK `Substance`, PROTECT | `washout` only; required |
| `days` | positive whole number, may be empty | `washout` only |
| `text` | text, at most 500, not blank | all: the requirement in plain words as the source states it |

A check constraint per kind refuses a field that does not belong to the kind. At most one row that is not `retired` for a biomarker, a kind and a substance.

`Appointment`:

| Field | Type | Constraint |
|---|---|---|
| `owner` | FK user, CASCADE | |
| `day` | date | not more than 366 days back or ahead of the server date when written (the session bounds, `backend/protocols/therapy.py:43-45`) |
| `time` | time of day | may be empty |
| `place` | text, at most 200 | may be blank; never public |
| `note` | text, at most 500 | may be blank; never public |
| `category` | the analyte category of its items | all items share it |
| `report` | FK `core.LabReport`, SET_NULL | set means done; must belong to the owner |
| `cancelled_at` | date and time | set means cancelled; not together with `report` |
| `created_at`, `updated_at` | date and time | |

Index on `(owner, day)`. Status is derived: cancelled if `cancelled_at`, done if `report`, else open. No stored status column, so a deleted report reopens the appointment without any extra code.

`AppointmentItem`: `appointment` (FK, CASCADE), `biomarker` (FK, PROTECT); unique together. At least one item per appointment (checked by the service).

`PlannerSettings`: `owner` (one-to-one, CASCADE), `pooling_horizon_days` and `reminder_lead_days` (whole numbers from 0 to 366, default 0), `updated_at`. No row means both are zero.

### 3.5 `dailylog` (new app)

`WellnessCheck`:

| Field | Type | Constraint |
|---|---|---|
| `owner` | FK user, CASCADE | |
| `day` | date | unique with `owner` |
| `mood`, `energy`, `sleep_quality` | small whole number | empty, or from 1 to 5 |
| `sleep_minutes` | small whole number | empty, or from 0 to the minutes of one day |
| `note` | text, at most 500 | may be blank; never public |
| `created_at`, `updated_at` | date and time | |

A check constraint refuses a row whose five parts are all empty. Only one service function writes a row, on the owner's explicit action, like `set_adherence` (`backend/protocols/nutrition.py:156-179`).

### 3.6 Not stored

Due intakes, adherence figures, the panel, requirements, plan items, statuses, Overdue days, proposed draws, lab requests, projections, calendar days. Each is a pure function of stored rows.

### 3.7 Erasure and export

Every personal model above has `owner` with CASCADE, so the existing erasure removes it (`backend/accounts/views.py:168-203`). The reference models hold no personal data; an erased approver leaves `approved_by` empty and `approved_by_name` in place. The full personal data export of s01 is not built yet (`openspec/changes/s01-spec-discovery/tasks.md:15`); task k4 adds the M05 models to its list so that the export test catches them, as it caught the M04 models (`docs/STATE.md:14`).

## 4. API

General rules, the same as the M04 routes (`docs/contracts/m04.md:11-14`, `:54-60`): every route needs a signed-in user and returns only that user's rows; a row of another user is a `404`; no credentials is `401`; a browser-session write without a CSRF token is `403`; a body that is not a JSON object, an unknown key or a refused value is `400` with one message under one key (the field, or `detail`); a text with a NUL character or a character that cannot be stored is refused with `400` (so the known `500` of Q1700, Q1725 and Q1800 is not repeated); over the rate is `429`. `405` and `415` are not listed (Q1600, Q1602). Dates are `YYYY-MM-DD`. A decimal is text. Counts are whole numbers.

### 4.1 Daily log (prefix `/api/daily-log/`)

| # | Route | Methods | Statuses | Notes |
|---|---|---|---|---|
| 1 | `today/?date=` | `GET` | 200, 400, 401, 429 | existing (scope `daily_today`), same place; adds `mark_method` on every markable item, `key` and a nullable `id` on intake items, items of kind `measurement` and `appointment` from the registered providers (no mark URL: a measurement is done when its result is recorded), and `summary` |
| 2 | `intakes/?date=` | `GET` | 200, 400, 401 | existing; rows come from the due list of D1; each row adds `key`, `version`, `mark_url`, `superseded`; `id` is null until marked; adds `unscheduled` (interventions with no typed cadence) |
| 3 | `intakes/{pk}/state/` | `POST` | 200, 400, 401, 403, 404, 429 | existing, unchanged; stored rows only |
| 4 | `intakes/{protocol}/{version}/{intervention_key}/{day}/{occurrence}/` | `GET`, `PUT`, `DELETE` | `GET` 200, 401, 404; `PUT` 200, 400, 401, 403, 404, 429; `DELETE` 204, 401, 403, 404, 429 | new. `PUT {state, amount?, unit?}` marks (creates the row at the first mark); `DELETE` clears. `404`: not the owner's protocol, no such version, or an occurrence that is neither due nor stored. `400`: a day outside the bounds, a bad state or amount. Scope `intake_state` |
| 5 | `wellness/?from=&to=` | `GET` | 200, 400, 401, 429 | at most 366 days; only the days that have a check; scope `daily_wellness` |
| 6 | `wellness/{day}/` | `GET`, `PUT`, `DELETE` | `GET` 200, 401, 404; `PUT` 200, 400, 401, 403, 429; `DELETE` 204, 401, 403, 404, 429 | `PUT {mood?, energy?, sleep_quality?, sleep_minutes?, note?}` replaces the day |
| 7 | `adherence/?from=&to=&protocol=` | `GET` | 200, 400, 401, 404, 429 | counts and fraction per kind (D5); `protocol` is optional and narrows the intake figures; `404` for a protocol that is not the owner's; `to` not later than one day after the server date; scope `daily_adherence` |
| 8 | `history/?from=&to=` | `GET` | 200, 400, 401, 429 | at most 31 days; one entry per day with the counts per kind, the nutrition day and the wellness check; scope `daily_adherence` |

The therapy route `therapy-sessions/` of `backend/protocols/daily_log_urls.py:10` is unchanged.

Shape of an intake row of route 2 (new keys in bold): `id` (**null until marked**), **`key`** (`"<protocol>/<version>/<intervention_key>/<day>/<occurrence>"`), `protocol`, **`version`**, `intervention_key`, `intervention`, `occurrence_index`, `dose`, `slot`, `state`, **`mark_url`**, **`superseded`** (true for a mark made under an earlier version of that day).

Shape of an adherence answer of route 7:

```json
{ "from": "…", "to": "…", "protocol": null,
  "kinds": {
    "intake":           { "due": 0, "done": 0, "partial": 0, "skipped": 0, "missed": 0,
                          "marked": 0, "not_marked": 0, "marked_outside_plan": 0,
                          "fraction": null, "percent": null,
                          "basis": { "code": "from_protocol_versions", "params": {}, "text": "…" } },
    "therapy_session":  { "…": "same keys", "basis": { "code": "stored_sessions_only" } },
    "exercise_session": { "…": "same keys", "basis": { "code": "present_exercise_profile" } },
    "nutrition_day":    { "followed": 0, "deviated": 0, "basis": { "code": "logged_days_only" } }
  } }
```

`fraction` is `{"numerator": n, "denominator": d}` or null; `percent` is a whole number or null. The zeros above only show the shape.

### 4.2 Planner (prefix `/api/planner/`)

| # | Route | Methods | Statuses | Notes |
|---|---|---|---|---|
| 9 | `plan/?as_of=&type=&status=` | `GET` | 200, 400, 401, 429 | the table: `as_of`, `settings`, `gaps`, `items`; `type` and `status` may repeat; scope `planner_read` |
| 10 | `draws/?as_of=` | `GET` | 200, 400, 401, 429 | proposed draws with their items, merged requirements and splits; each draw has a `key` derived from its collection type, its date and its analytes |
| 11 | `draws/{key}/request/?as_of=` | `GET` | 200, 400, 401, 404, 429 | the lab request of one proposed draw; `404` when the plan of that day has no draw with that key (the plan changed since the list was read; the page then says so and links back to the draws) |
| 12 | `appointments/?from=&to=&status=` | `GET`, `POST` | `GET` 200, 400, 401; `POST` 201, 400, 401, 403, 429 | `POST {day, time?, place?, note?, biomarkers: [loinc_code]}`; the answer lists `late_items`; scope `planner_write` |
| 13 | `appointments/{pk}/` | `GET`, `PATCH`, `DELETE` | 200 or 204, 400, 401, 403, 404, 429 | `PATCH` may change the day, time, place, note, analytes, or cancel |
| 14 | `appointments/{pk}/request/` | `GET` | 200, 401, 404 | the lab request of an appointment |
| 15 | `appointments/{pk}/close/` | `POST` | 200, 400, 401, 403, 404, 429 | `{report}`; the answer says which analytes the report holds and which it does not; `400` when the report is not the owner's |
| 16 | `appointments/{pk}/reopen/` | `POST` | 200, 401, 403, 404, 429 | removes the link |
| 17 | `settings/` | `GET`, `PUT` | 200, 400, 401, 403, 429 | `{pooling_horizon_days, reminder_lead_days}`; zeros when never set |
| 18 | `calendar/?from=&to=` | `GET` | 200, 400, 401, 429 | at most 31 days; per day: intake counts, therapy sessions by type, exercise sessions by kind, measurements, draws, appointments, items of registered sources; the eating window once |
| 19 | `year/?from=&to=` | `GET` | 200, 400, 401, 429 | at most 366 days; measurement items only, with `projected` |
| 20 | `reference/` | `GET` | 200, 401 | the approved Safety Core items and pre-analytic requirements with their sources; for the "what the planner knows" section |

And under the catalog: `GET /api/substances/{pk}/safety-rules/` (200, 401, 404): the approved rules of one substance with their sources. This is what the scenario `interventions-and-catalog::safety-markers-travel-with-the-substance` shows on the substance page.

Shape of a plan item of route 9:

```json
{ "loinc_code": "…", "name": "…", "category": "blood",
  "types": ["safety_core", "substance_safety"],
  "status": "overdue", "safety_signal": true,
  "due_on": "…", "in_days": null, "overdue_days": 0,
  "last_result": { "date": "…", "report": 0 },
  "reasons": [ { "type": "substance_safety", "rule": 0, "protocol": 0, "intervention": "…",
                 "phase": "titration", "interval_days": 0, "active_days": 0,
                 "due_on": "…", "overdue_days": 0, "paused": false,
                 "sentence": { "code": "overdue_substance", "params": {}, "text": "…" },
                 "source": { "name": "…", "version": "…", "url": "…", "retrieved_at": "…", "licence": "…" },
                 "approved": { "by": "…", "at": "…" } } ],
  "requirements": [ { "kind": "fasting", "text": "…", "source": {} } ],
  "appointment": null, "projected": false }
```

The zeros and the dots only show the shape; no value is suggested.

### 4.3 Contract

- A route is described in the contract of the URL file it lives in, because each contract test compares its URL files with its contract in both directions (`docs/contracts/m04.md:37-40`; Q1724, `docs/QUESTIONS.md:767`).
  - A new file `openspec/contracts/m05/api.json` (OpenAPI 3.1 written as JSON, Q1570) describes the routes of the two new URL files: routes 5 to 8 (`backend/dailylog/urls.py`) and 9 to 20 (`backend/planning/urls.py`).
  - Routes 1 to 4 live in `backend/protocols/daily_log_urls.py` and are in `openspec/contracts/m04/api.json`: the `Intake` and Today schemas are edited, and route 4 is added with `IntakeOccurrence` and `IntakeMark`, by the tasks that build them.
  - The safety-rules route lives in `backend/substances/urls.py` and is in `openspec/contracts/m03/api.json` with the schema `SafetyRule`; the intervention and measure schemas of that file gain the keys of D3.
- A test `backend/tests/test_contract_m05.py` validates every answer of routes 5 to 20 against the new contract and compares the routes of `backend/dailylog/urls.py` and `backend/planning/urls.py` with its paths in both directions. The M03 and M04 contract tests cover what is added to their files.
- Only the keywords the checker validates are used (`docs/CONTRACTS.md:154-167`): no `allOf`, no `pattern`, no `minimum`; a nullable value is written as a list of types.

**Mappings.** Every schema this change adds, in the new contract and in the two existing ones, states `x-mapping: none`, because no repository document states a FHIR or OMOP mapping for it:

| Schema | Mapping stated in the contract | Why | Candidate to read at the source (not verified here) |
|---|---|---|---|
| `IntakeOccurrence`, `IntakeMark` | `x-mapping: none` | the repository maps an intake event to OMOP `DRUG_EXPOSURE` and to a FHIR `MedicationAdministration` only through export functions that no route calls (`docs/omop/drug-exposure-mapping.md:55`); the M04 contract states none for the same reason (Q1820, `docs/QUESTIONS.md:812`) | none new |
| `WellnessCheck`, `WellnessSeries` | `x-mapping: none` | no document | FHIR `Observation`; OMOP `OBSERVATION` |
| `AdherenceSummary`, `AdherenceCounts`, `History`, `HistoryDay` | `x-mapping: none` | no document; a derived figure | FHIR `Observation`, or no export |
| `Plan`, `PlanItem`, `PlanReason`, `PlanGap` | `x-mapping: none` | no document. The repository has read that `CarePlan` has `activity` and `period` and that `PlanDefinition` is "a pre-defined group of actions" with `timing[x]` (`docs/ecosystem/m03-interventions-protocols.md:77`), as export targets for a protocol | FHIR `CarePlan` |
| `Draw`, `LabRequest`, `LabRequestAnalyte` | `x-mapping: none` | no document | FHIR `ServiceRequest` |
| `Appointment`, `AppointmentCoverage` | `x-mapping: none` | no document | FHIR `Appointment` |
| `SafetyRule`, `SafetyCoreItem`, `Requirement` | `x-mapping: none` | no document | FHIR `PlanDefinition` action |
| `Source` | `x-mapping: none` | as in the M01 contract (Q1621, `docs/QUESTIONS.md:734`) | — |
| `PlannerSettings`, `Calendar`, `CalendarDay`, `YearView`, `Sentence`, `Refusal` | `x-mapping: none` | a setting, a view, a message, an error body | — |

Coded fields: every `loinc_code` is marked `x-coded: true` with `x-code-system: http://loinc.org`, the URI the code already uses (`backend/core/fhir.py:19`). Nothing else is marked: a phase, a status, a type, a kind and a state are closed local lists, written as `enum` and compared with the code's constants by a test, as M04 does (`docs/contracts/m04.md:51-52`). A code for "mood", "energy" or "sleep quality" is not written until one is fetched and cited (M05-Q14).

A mapping is added later by a task of its own that fetches the page it cites (Fabio's answer on the FHIR licence, `docs/QUESTIONS.md:566`), together with a change of the contract test.

## 5. Pages and flows

All pages are static pages of the export (`docs/ROADMAP.md:20`), behind the sign-in guard, with the bottom bar. No new dynamic `[param]` route is added (each would need an entry in `DYNAMIC_ROUTES`, `backend/biohackit/frontend_views.py:27-31`); a page that shows one object takes its id from the query string.

| Page | New or changed | What it shows and does |
|---|---|---|
| `/today` | changed | the three existing groups; a new group "Measurements" (coming due, due, overdue with its sentence, today's appointment); a line with the numbers pending; links to the wellness check of the day and to the planner. The "Done" action sends `PUT` or `POST` as `mark_method` says |
| `/intakes` | changed | the day's intakes by slot from the computed list; mark by the natural key; a "Clear" action; a notice listing the interventions that have no typed schedule, with a link to the protocol; a mark made before a plan change is labelled |
| `/log/wellness` | new | the check of a day (default today): three groups of five labelled choices, hours and minutes of sleep, a note; save, change, remove |
| `/log/history` | new | a period picker (at most 31 days); the adherence of the period per kind, each with its counts, its sentence and where its counts come from; a table with one row per day |
| `/planner` | new | the gaps first; then the table of plan items with type, status, due date, reasons (each opens its rule, source and approver); filters by type and status; links to the calendar, the year view, the proposed draws, the appointments, the settings |
| `/planner/calendar` | new | a month as a table of days; per day the intake count, sessions, eating window, measurement items, draws, appointments, items of registered sources; previous and next month |
| `/planner/year` | new | twelve months of measurement items; projected dates marked |
| `/planner/draws` | new | each proposed draw: date, analytes, preparation with sources, splits with their reason; actions "Lab request" and "Record an appointment" |
| `/planner/request` | new | the lab request of `?draw=` or `?appointment=`; a print action; the "not a medical order" sentence |
| `/planner/appointments` | new | open, done and cancelled appointments; a form (pre-filled from a draw); "Add the results" (opens `/labs/new` or `/labs/import` with the appointment id and closes the appointment after the save); "Link a report"; "Reopen"; "Cancel" |
| `/planner/settings` | new | the pooling horizon and the lead time, each with one sentence that says what it does |
| `/protocols/[id]`, `/protocols/new` | changed | per intervention: a typed schedule (mode, times a day, days of the week or interval, optional first day), a catalog link (a picker), a phase; per measure: an interval in days and "optional" |
| `/substances` | changed | a substance shows its approved safety rules with their sources |
| `/more` | changed | links to the history and the planner (`frontend/src/app/more/page.tsx:21-29`) |
| `/labs/new`, `/labs/import` | changed, small | when opened with `?appointment=`, a line says which appointment the report is for, and the close call follows the save |

The bottom bar keeps its four links (`frontend/src/components/BottomNav.tsx:16-23`): four fit 320 px and the planner is reached from Today and from More in two taps.

### Flows

1. **Morning check-off.** Today → "Done" on each intake (one tap, `PUT`) → the row shows "Done" and keeps focus (`frontend/src/app/today/page.tsx:57-60`). A wrong tap: `/intakes` → choose another state or "Clear".
2. **A plan that cannot be checked off.** The owner activated a protocol with free-text schedules only. `/intakes` says: "3 interventions have no typed schedule, so they cannot be checked off" with a link. The owner opens the protocol, sets the schedules, gives a reason; the new version takes effect the same day.
3. **Wellness in half a minute.** Today → "Wellness check" → three choices and the sleep → Save. The history shows it the same moment.
4. **How well did I follow it?** `/log/history` → the period → "Intakes: 9 of 10 marked intakes were taken as planned (as you reported). 4 due intakes were not marked and are not counted." (the numbers are computed from the person's own marks).
5. **What should I measure and when?** `/planner`: the gaps ("Magnesium is not linked to the catalog, so no safety rule was checked for it"), then the table. An overdue safety item shows the sentence and opens the rule with its source.
6. **Fewer needles.** `/planner/draws` → a draw on the earliest due date with its analytes and preparation → "Lab request" → print → "Record an appointment" (date, place) → the appointment is on the calendar and on Today on its day.
7. **Closing the loop.** After the draw: the appointment → "Add the results" → the lab page → save → the appointment is done and linked; the plan moves each analyte's due date from the result's date.
8. **A pause.** The owner pauses the protocol with a reason. The items of that protocol show "paused with the protocol"; their Overdue count stands still; nothing is due in the daily log.
9. **Changing phase.** The owner sets an intervention from titration to maintenance with a reason; the next due dates use the maintenance interval of the rule.

## 6. Accessibility and languages

WCAG 2.2 AA is frozen. Points that need care in this module, each checked by a unit test with axe or by the mobile gate (`docs/mobile-gate.md`):

- **Structure (1.3.1).** One `h1` per page; groups as headed sections; the history and the plan as real tables with a caption and header cells with scope; each wellness scale as a `fieldset` with a `legend` and five radio buttons with visible labels.
- **Not by colour alone (1.4.1).** Every state and status is a word; an icon or a colour only repeats it.
- **Reflow and zoom (1.4.10, 1.4.4).** No horizontal scroll of the page at 320 CSS px. A wide table becomes one block per row at narrow widths (the label of each cell is repeated); no table is squeezed into a scrolling box that a keyboard cannot reach.
- **Keyboard (2.1.1) and no dragging (2.5.7).** The calendar is a table whose days hold links and buttons; previous and next month are buttons; nothing is dragged. An appointment is moved by editing its date.
- **Focus (2.4.3, 2.4.11).** After a mark, focus stays on the row's status line, as today (`frontend/src/app/today/page.tsx:45-47`, `:57-60`). After a save that removes a control, focus moves to the message. Pages keep the bottom padding that stops the fixed bar from hiding the focused element.
- **Target size (2.5.8).** Controls keep the 44 px minimum the existing pages use (`min-h-11`), above the 24 px the gate checks.
- **Errors and status (3.3.1, 3.3.3, 4.1.3).** A refused value is named next to its field in plain words; a save is announced with `role="status"`, a failure with `role="alert"`, as on the existing pages (`frontend/src/app/intakes/page.tsx:69-71`).
- **No repeated entry (3.3.7).** The dose is never typed again; the appointment form is pre-filled from the draw; the lab page knows which appointment it serves.
- **Dates and times.** Native date and time inputs, as on `/intakes` (`frontend/src/app/intakes/page.tsx:60-68`).
- **Print.** The lab request has a print style: black on white, no navigation, the page language set.
- **Plain language.** Every number has one sentence that explains it (`docs/ROADMAP.md:14-15`): the adherence fraction, the Overdue days, the active days, a projected date, the horizon.

Languages:

- New string groups in `frontend/src/lib/i18n.ts` (the file's pattern: an interface, an English object, a record by locale; `frontend/src/lib/i18n.ts:1065-1117`): `wellnessStrings`, `historyStrings`, `plannerStrings`, `calendarStrings`, `drawStrings`, `appointmentStrings`, `plannerSettingsStrings`, and additions to `todayStrings`, `intakesStrings`, `protocolStrings`, `moreStrings`.
- English first. Italian and Chinese fall back to English until translated, and the content then carries the English language mark, as the existing pages do (Q86; `frontend/src/app/more/page.tsx:12-17`).
- Sentences with numbers are templates chosen by the language's plural rule; no sentence is built by joining pieces. Numbers and dates use the browser's `Intl` formatters; the first day of the week follows the locale, with Monday as the fallback.
- The API never sends a sentence the page cannot translate: D16.
- Analyte names are shown as the registry holds them, with the LOINC code; translated analyte names are not part of this change.

## 7. Privacy and consent

- **Owner-only.** Every route of this change returns data to its owner only. No public route, no public serializer and no snapshot code is added. A test fails if a route of `dailylog` or `planning` is reachable without credentials.
- **Sensitive by nature.** Mood, energy and sleep are health data of a sensitive kind; an appointment's place says where a person will be; a note can hold anything. The note and the place are never public: no code path publishes them, in this change or later (M05-Q21). Whether the scores, the adherence counts and the plan become public by default is a decision for M09 and M12, asked now so that nothing is built on an assumption.
- **Consent.** The public-by-default consent of onboarding (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-42`) covers nothing new here, because nothing new is public.
- **Erasure and export.** Section 3.7.
- **Who set a mark.** The intake event already stores who set the state and when (`backend/protocols/models.py:223-230`). When a manager acts for a person (M11), the same fields attribute the mark (`openspec/specs/management-and-delegation/spec.md:33-39`). The new models are written only by their owner in this change.
- **On the device.** The service worker caches no `/api/` answer with user data (Q503, `docs/QUESTIONS.md:533`). The natural key of an intake holds ids, a date and a number, no substance name, which is what the offline queue may keep (Q504, `docs/QUESTIONS.md:534`).
- **In logs.** No health value, note or place is written to the process log. No background job is added, so no job payload exists.
- **No message leaves the app.** No e-mail, no push (D7).
- **Reference rows.** A safety rule holds the name of the curator who approved it; that is a staff member's name shown to signed-in users. It is said so in the admin page where the approval is given.
- **Abuse bounds.** Rate limits on every new route; a cap on stored appointments; text lengths (D18).
- **Demo.** Generated records belong to demo users and are never attributed to a forum poster (section 9).

## 8. Migration

- **Schema.** New tables for `dailylog.WellnessCheck`, `planning.SafetyCoreItem`, `planning.PreAnalyticRequirement`, `planning.Appointment`, `planning.AppointmentItem`, `planning.PlannerSettings`, `substances.SafetyRule`; two indexes in `protocols`. ORM only; no raw SQL; SQLite first, PostgreSQL by the secondary job (Q727, `docs/QUESTIONS.md:578`). Nothing is seeded by a migration.
- **Existing data.** None is rewritten. Stored protocols and versions have no new key and read as "no typed schedule, not linked, phase not declared". Stored intake events stay valid; one without a state is read as pending.
- **API.** Routes 1 and 2 change shape (`id` may be null, new keys). They are not public and have one reader, the app, which changes in the same tasks; the contract and its tests change with them. Route 3 is unchanged.
- **Settings.** Two entries in `INSTALLED_APPS`, two includes in `backend/biohackit/api_urls.py`, four rate scopes, two lines in `tools/mypy/strict_apps.txt`.
- **Removed.** `generate_intake_events` and the tests that only test it (D2).
- **Order.** The timeline and the facet keys land first and change no behaviour. The computed intake list replaces the stored one in one task with its page. The planner lands as new routes and pages; nothing existing depends on it.
- **Going back.** Each new table can be dropped; the facet keys are optional and ignored by older code paths that read only the keys they know.

## 9. Demo data

The demo must show every feature with the same three personas on one timeline (`self-tracker`, `clinician-guided-protocol`, `n-of-1-researcher`; `backend/demo/personas.py:28-32`). What M05 adds to `load_demo`, all by code and none by AI:

| Step | Rule | Needs |
|---|---|---|
| Activate each persona's protocol | through `protocols.services`, with the level and reason Fabio names; a `research` level logs the acknowledgment | M05-Q12 |
| Typed cadence per intervention | from the closed frequency wording (`backend/demo/extract.py:78-83`): daily, twice daily, every other day, weekly | — |
| Catalog link per intervention | the registry substance the loader matched (`backend/demo/load.py:300`) | — |
| Phase | a word per persona from Fabio's answer | M05-Q12 |
| First tracked day | set back by the demo-only service, so that the generated log has days to live on | M05-Q13 |
| Declared measures | each analyte of the persona's lab series, with the spacing of that persona's own report dates as its interval | x05 b3a2 (a dataset with lab series) |
| Marks, wellness checks | generated from the fixed seed and the load date by the rule of M05-Q13 | M05-Q13 |
| Appointments | one done appointment per lab report date, linked to the report; one open appointment on the next proposed draw | x05 b3a2 |
| Safety Core items, safety rules, pre-analytic requirements | only real, cited, approved rows; never demo inventions | M05-Q8, M05-Q9 |
| Study timepoints | registered by the M06 slice | M05-Q27 |

Each feature and the demo records that show it are listed in task l5 (the walkthrough map) and checked by z1. The features that stay unshown until an answer are named there, so that the demo check fails on them openly instead of passing on an empty screen.

Generated records are described in `docs/DEMO-DATA.md` under a new heading, and one sentence is added to the x05 delta so that the rule is specified: demo interaction records are generated by a documented rule, belong to demo users and are never attributed to a post.

## 10. Risks

| # | Risk | Effect | Answer |
|---|---|---|---|
| 1 | No cited source for rules arrives | the planner shows declared measures only; three main-spec scenarios are tested on fixtures and not shown in the demo | the plan says "no safety rule is stored yet" (D15); M05-Q8 is the first question to answer |
| 2 | The demo dataset stays empty (Q1395, Q1396) | no last-result dates, no done appointment | M05 tasks are tested on fixtures; l-tasks are blocked and say so |
| 3 | D1 and D2 change shipped M04 code | regressions in `/intakes` and Today | the pure function lands first with its own tests; the switch is one task with the page; the contract tests catch drift |
| 4 | Free-text interventions stay unlinked | safety rules silently not applied | never silent: gap `intervention_not_linked` on top of the plan; the protocol form offers the picker |
| 5 | The phase is never updated | a dense cadence for ever, or the shorter interval for ever | gap `phase_not_declared`; the item shows which phase was used |
| 6 | The Overdue sentence is read as medical advice | regulatory and ethical | a statement only; a test checks the template holds no instruction; wording reviewed by Fabio (M05-Q10) |
| 7 | The lab request is taken for a prescription | a laboratory refuses it, or accepts it wrongly | one clear sentence on the page and the print; M05-Q18 |
| 8 | Day boundaries are UTC | a change near midnight is dated a day off for some people | stated in the user guide; M05-Q6 |
| 9 | A same-day plan change leaves marks under the old version | one day's "not marked" count is off | shown and labelled; M05-Q19 |
| 10 | Long periods and large regimens make the due list slow | a slow adherence read | counting streams the due list and never builds it in memory; a test with a hundred and thirty intakes a day (`openspec/specs/pills-management/spec.md:43-46`) and a year; rate limit |
| 11 | Exercise and nutrition have no plan history | their past "due" numbers move when the plan changes | the answer says so (D5); a follow-up to keep plan history is a question for M04 (Q453, Q476) |
| 12 | Two curators, two sources, one cadence | a due date needs one number | one approved rule per pair; the note records the disagreement; M05-Q17 |
| 13 | The calendar is hard to make accessible | a WCAG failure | the table is the equivalent by requirement; the calendar is a plain table without custom widgets |
| 14 | The change is large | a long branch, many lanes | task groups have disjoint files; the daily log (TG-c to TG-f) and the planner (TG-g to TG-j) can run in parallel after TG-c |
| 15 | The Study overlay cannot be shown before M06 | one feature of M05 stays open | stated in z1; M05-Q27 |
| 16 | Pulsed regimens cannot be typed | they cannot be checked off | listed as "no typed schedule", never guessed; M05-Q4 |
| 17 | An approver's account is erased | the rule would lose its provenance | the name is kept on the row (D9) |

## 11. Effects on other capabilities and changes

Text in other open changes that task a2 edits in the same commit (each describes the situation before M05):

| File | Line | Now | After |
|---|---|---|---|
| `openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md` | 4 | "Planned measurements SHALL be left out until M05 exists." | the read also lists measurements that are due, overdue or coming due, and the appointments of the day; they carry no mark URL |
| `openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/daily-log-and-adherence/spec.md` | 8 | "the event is stored without a state" | "the event has no state" |
| `openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md` | 41 | personas hold posted or sampled values | one added sentence on generated interaction records (section 9) |

Scenarios of other capabilities that the tests of this change tag for the first time:

| Scenario | Covered by |
|---|---|
| `pills-management::schedule-appears-where-the-user-acts` (calendar clause) | the calendar tasks i4 (API) and j2 (page) |
| `exercise-reporting::exercise-on-the-weekly-plan` | i4, j2 |
| `therapeutics-management::session-scheduled-and-reminded` | i4, j2 |
| `nutrition-management::fasting-pattern-declared-and-scheduled` | the calendar clause is covered by i4 and j2; the id is tagged only when the meal-timed intake clause, which belongs to `pills-management`, is covered too |
| `protocols::pausing-stops-overdue-accrual` | h3 |
| `interventions-and-catalog::safety-markers-travel-with-the-substance` | h1 (the panel), with the catalog route of g1 |
| `safety-guardrails::inheriting-on-copy` | h1 (a fork keeps `substance_id`, so the follower's panel holds the rule's markers) |
| `studies-nof1::battery-scheduled` | interface only in h5; tagged by M06 |
| `daily-log-and-adherence::intake-reminder` (s01) | d3 |
| `measurement-planning::request-lists-the-pooled-analytes`, `::record-an-appointment`, `::result-closes-the-appointment` (s01) | i2, i3, j4, j5 |

Left for others: `daily-log-and-adherence::measurement-and-restock-reminders` needs M11 for its restock half; `protocols` "System proposes the measurement side" needs M07 and M08.

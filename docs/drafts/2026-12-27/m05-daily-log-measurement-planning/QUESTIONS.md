# M05 — Questions for Fabio (DRAFT)

Format: question · why it is asked · options · recommended default. Work continues with the default; Fabio may reverse it.
The ids `M05-Q1` … are local to this draft. They get their final numbers when task a2 appends them to `docs/QUESTIONS.md` (the highest number there today is Q2473, `docs/QUESTIONS.md:915`).
"Blocks" names the tasks of `tasks.md` that cannot be finished before the answer.

No option below contains a clinical number. Where a number is needed, the question asks who or which source supplies it.

## Group A — the daily log

**M05-Q1 · Are pending intakes stored rows, or computed?** (changes a working assumption of M04)
M04 stores an intake event without a state while it is pending (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/specs/daily-log-and-adherence/spec.md:6-9`; `backend/protocols/models.py:204-205`), and creates such rows with `generate_intake_events` (`backend/protocols/intake.py:26-62`), which no production code calls. Exercise sessions already work the other way: due sessions are computed on each read and a row is stored only when the user marks one (Q479, `docs/QUESTIONS.md:527`).
- (a) **Computed.** The intakes due on a day are a pure function of the immutable protocol versions; a row is stored at the first mark. Past adherence is then the same whenever it is computed, and does not depend on whether the application was running. Cost: the M04 intake read, the mark route, the `/intakes` page, their tests and the M04 contract change (tasks d1 to d5).
- (b) Stored, created by a job each night and at each protocol change. Needs a scheduler that the self-contained runtime does not promise on a desktop that is switched off, and a catch-up rule.
- (c) Stored, created when the day is first read. A `GET` would write, against the stated rule "Reading writes nothing" (`docs/api-daily-log.md:15`).
Recommended default: **(a)**. The sentence "the event is stored without a state" of the M04 delta is then reworded to "the event has no state" in the same commit (task a2). Blocks: nothing; reversing it later means redoing TG-d.

**M05-Q2 · How is an intervention linked to a catalog substance?**
A safety rule is keyed by substance; an intervention has a name as text (`backend/protocols/facets.py:164-173`). Q1448 already notes the missing reference (`docs/QUESTIONS.md:681`).
- (a) **An optional `substance_id` chosen by the owner in the protocol form** (a picker over the catalog), plus the ingredients of the product the intervention names. Nothing is linked by matching names. An unlinked intervention is listed by the planner as "not checked".
- (b) Link automatically when the name equals a reviewed synonym (the resolver of `POST /api/substances/resolve/`), and let the owner undo it.
- (c) Make the link mandatory before a protocol can leave Draft.
Recommended default: **(a)**; (b) can follow as a suggestion shown in the form, never applied without the owner's action. (c) would block a user whose compound is not in the catalog, and the catalog is empty on a new instance (Q1397, `docs/QUESTIONS.md:692`).

**M05-Q3 · Where does the phase of an intervention come from, and what if it is missing?**
The main spec asks for a denser cadence "during initiation/titration" (`openspec/specs/measurement-planning/spec.md:17-22`). Nothing stores a phase.
- (a) **The owner declares it** on the intervention: `initiation`, `titration` or `maintenance`, stored in the protocol version. A change is a new version with a reason. No phase is derived.
- (b) Derive it from time: "initiation lasts N days after the start or a dose change". N would have to come from a cited source for each substance; none is stored.
- (c) Derive it from dose changes only (a change of amount starts a titration that the owner ends by hand).
When no phase is declared: (i) **use the shorter of the stored intervals and say so**; (ii) compute no due date until the owner declares a phase; (iii) assume maintenance.
Recommended default: **(a)** with **(i)**: more surveillance, never less, and the plan shows "phase not declared". (iii) would lower surveillance silently.

**M05-Q4 · Cycle patterns that the typed cadence cannot express.**
The typed cadence knows daily, days of the week and an interval in days (`backend/core/cadence.py:15-18`). The domain model also asks for pulsed and on-off patterns, with the example "days 1–3 of each month" (`openspec/specs/domain-model/spec.md:38-44`). The protocol has a `cycles` facet (label, on days, off days) that is not tied to an intervention (`backend/protocols/facets.py:204-211`).
- (a) **Not in M05.** An intervention whose pattern cannot be typed keeps an empty cadence, is listed as "no typed schedule" and is not counted in adherence.
- (b) Add an optional on/off overlay to the intervention (on for a number of days, off for a number of days, counted from the first day). Simple arithmetic; it does not cover "days of the month".
- (c) Add a calendar-month pattern as a new cadence mode.
Recommended default: **(a)** for this change, and a follow-up task in M03 for (b) and (c), because the cadence is shared with therapies and exercise and its modes are a decision of their own (Q156, `docs/QUESTIONS.md:403`). Consequence to accept: a senolytic taken three days a month cannot be checked off until that follow-up.

**M05-Q5 · What exactly is "the adherence percentage"?**
The main spec names the four states and "daily and cumulative adherence" and gives no formula (`openspec/specs/daily-log-and-adherence/spec.md:17-23`). The default already taken says a pending event "is never counted" (Q150, `docs/QUESTIONS.md:391`).
- Numerator: (a) **only `done`** ("taken as planned"); (b) `done` and `partial`; (c) `done` plus a share for `partial` (a weight that somebody would have to choose).
- Denominator: (a) **the marked events**; (b) all due events, so that an event not marked counts as not taken.
- Minimum before a figure is shown: (a) **none; the counts are always shown with the figure**; (b) a minimum number of marked events (a number somebody would have to choose).
Recommended default: **`done` over marked, no minimum, the number not marked shown apart**, and all four counts always visible. The down-weighting rule for a cohort stays in M12.

**M05-Q6 · Calendar dates without a time zone.**
No user time zone is stored (Q454, `docs/QUESTIONS.md:517`). The effective day of a protocol version is the UTC date of its creation (`backend/protocols/omop.py:65`). For a person far from UTC, a change made near midnight is dated one day off, and "today" for the plan is the date the app sends.
- (a) **Keep it**: the app sends the person's calendar date, the server accepts it within one day of its own date, and a version takes effect on the UTC date of its creation.
- (b) Store an IANA time zone on the profile and derive every "today" and every effective day from it. Needed anyway the day reminders are sent by the server (Web Push, x03 TG-h).
- (c) Let the app send the person's calendar date when a version is created and store it on the version.
Recommended default: **(a)** now, **(b)** together with x03 TG-h. The limit is written in the user guide.

**M05-Q7 · The wellness check: parts, wording, privacy.**
The main spec gives "mood 1–5, energy 1–5, sleep hours, sleep quality 1–5, free notes" (`openspec/specs/daily-log-and-adherence/spec.md:25-26`).
- Must every part be filled? Default: **no, any part may be empty; a check with no part is not stored.**
- Sleep: default **hours and minutes, stored as whole minutes, for the night that ended on that day**, so that nothing is rounded.
- Words for the five points of each scale (for example from "very low" to "very good"): the default wording will be proposed in the page task and shown in the walkthrough; please correct it there. No published questionnaire is copied (its licence would have to be checked first).
- Is the series public by default, like biomarkers (`openspec/project.md:19`)? Default: **owner-only in M05; the note is never public; whether the three scores and the sleep duration become public by default is decided with M09 and M12** (see M05-Q21).

**M05-Q15 · Therapy sessions: stored, or computed like intakes?**
Therapy sessions are stored rows that exist only after the owner created them for a window (Q377, `docs/QUESTIONS.md:509`), and a state cannot be cleared (Q2145, `docs/QUESTIONS.md:877`). So therapy adherence can only count the sessions that were created.
- (a) **Leave therapy sessions as M04 built them**; the adherence of therapies says "only created sessions are counted".
- (b) Compute due therapy sessions from the cadence, as for intakes and exercise, and store a row at the first mark; add a clear.
Recommended default: **(a)** in this change, **(b)** as a follow-up in M04's change, so that the three logs end up with one rule.

**M05-Q16 · One adherence figure across kinds, and the place of nutrition days.**
Nutrition "feeds overall adherence" (`openspec/specs/nutrition-management/spec.md:32-33`), and no rule says how (Q451, `docs/QUESTIONS.md:511`). Adding pills, sessions and days into one figure needs weights.
- (a) **No overall figure.** One figure per kind; the adherence that qualifies a protocol's results is the intake adherence of that protocol.
- (b) An overall figure with a rule Fabio defines (which kinds, which weights).
Recommended default: **(a)**.

**M05-Q19 · A protocol is changed during a day on which intakes were already marked.**
The new version is in effect for the whole day (latest version of the day wins). Marks made earlier under the old version stay stored.
- (a) **Keep them, show them as "marked before the plan changed", and count them among the marked events of the day.** The intakes of the new version start as not marked.
- (b) Carry a mark over to the intake of the new version that has the same name and occurrence.
- (c) Make a new version take effect on the next day only.
Recommended default: **(a)**. (b) needs a rule for "the same intervention" across versions, which the model does not have (Q160, `docs/QUESTIONS.md:411`). (c) hides a change the owner just made.

**M05-Q22 · Uncertainty shown with an adherence figure.**
Every displayed number must carry its value, uncertainty, provenance and evidence level (`openspec/specs/scientific-method-and-evidence/spec.md:45-51`).
- (a) **Counts and words**: the figure is shown with the numbers marked, taken as planned and not marked, the words "as you reported it", and no interval.
- (b) Add a statistical interval for the fraction. The method would be chosen and cited in M06 (`statistical-methodology`).
Recommended default: **(a)** in M05; M06 decides (b).

**M05-Q28 · How far back may a mark be set or changed?**
A mark set weeks later rests on memory. The time of each mark is stored (`backend/protocols/models.py:230`).
- (a) **The same window as nutrition days and exercise sessions** (366 days back to one day ahead, `backend/protocols/nutrition.py:44-47`), and the history shows when each mark was set.
- (b) A shorter window. The number of days would be Fabio's choice.
- (c) Also report, with each adherence figure, how many marks were set on the day itself and how many later. This needs the time-zone answer of M05-Q6 to be exact.
Recommended default: **(a)**; (c) once a time zone is stored.

## Group B — the planner

**M05-Q8 · Which sources supply the Safety Core, the safety rules with their cadence, and the pre-analytic requirements?** (blocks the safety part of the demo)
The panel formula names a Safety Core of "~25-30 analiti" (`docs/hackingbiology-project-spec.md:188`) and safety rules "se assumi X, monitora Y con cadenza Z" (`docs/hackingbiology-project-spec.md:156`). No list, no rule and no cadence exists in the repository, and none may be invented. The reference workbook holds no cadence (`docs/spec-discovery/hb-protocol-structure.md:74-84`).
- (a) **Fabio names the sources** (for example the monitoring section of a medicine's official product information, a clinical guideline, an Evipedia review with its citation); a curator enters each row with its citation; a second person approves it.
- (b) An AI4L batch proposes rows from the literature; each stays a proposal until a curator attaches the source and approves it (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:16-29`).
- (c) A research programme like R1 (`docs/ROADMAP.md:70-81`) for safety rules, with its own OpenSpec change.
Recommended default: **(a) for a first small set that covers the substances of the three demo personas, then (c)**. Until an answer, the planner works on the measures each owner declares and says "no safety rule is stored yet". Blocks: l3, z1 (the features "Adding a nephrotoxic compound expands the panel", "Titration cadence", "Overdue framed against the drug" cannot be shown).

**M05-Q9 · Who is a curator, and where are rules entered?**
A rule goes live only when "a named curator approves it" (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:17`). The account model has staff users and no curator role (`backend/accounts/models.py:29-43`). The admin pages are hidden on staging (Q1552, `docs/QUESTIONS.md:611`).
- (a) **Any staff user approves; rows are loaded as proposals from a cited seed file by `seed_reference` and approved in the Django admin, or by an operator command that takes the curator's name.** The row keeps the approver's account and a copy of the name, so the approval survives the erasure of that account.
- (b) A dedicated curator role and a review page like `/substances/review`.
- (c) Two approvals by two different people before a rule is used.
Recommended default: **(a)** in M05; (b) and (c) with M08, which owns the full safety rule.

**M05-Q10 · Overdue for a marker that was never measured, and the wording.**
- When no result exists: (a) **due from the day the rule began to apply, never before the first tracked day of the protocol**, so that an imported, long-running protocol is "due now" on its first day and not "overdue by two years"; (b) due from the real start of the intake (`in_effect_since`), which can be years back; (c) not overdue until a first result exists.
- Wording: the template of the main spec, "rapamycin active for 94 days, liver panel overdue by 34" (`openspec/specs/measurement-planning/spec.md:37`). The number of active days counts the days on which the protocol was active since the substance entered it. For a marker never measured the sentence says "no result recorded". Please confirm that the sentence stays a statement and never adds "see a doctor" or "stop": escalation belongs to M08.
Recommended default: **(a)** and the plain statement.

**M05-Q11 · Defaults for the pooling horizon and the reminder lead time.**
"Pool analytes due within a near window" (`openspec/specs/measurement-planning/spec.md:24-25`) and "a measurement coming due" (`openspec/changes/s01-spec-discovery/specs/daily-log-and-adherence/spec.md:10-11`) both need a number of days. It is a preference, not a clinical value: pooling only ever moves a test earlier.
- (a) **Zero until the owner chooses** (same day only), with an invitation on the planner page to choose.
- (b) A product default that Fabio sets (two numbers of days).
- (c) No pooling and no early reminder until the owner chooses (the page asks first).
Recommended default: **(a)**; please give the two numbers if you prefer (b). The demo personas need a chosen horizon to show "Fewer needles" (M05-Q12).

**M05-Q17 · Two sources that disagree on a cadence.**
- (a) **One approved rule for a substance and an analyte.** The curator records the disagreement in the note of the rule and cites the source that was followed.
- (b) Several approved rules; the planner uses the shortest interval and shows every source.
- (c) Several approved rules; the planner shows the range and computes no due date.
Recommended default: **(a)**, because a due date needs one number and a person must be answerable for the choice.

**M05-Q18 · The lab request: format and wording.**
The source gives no format (Q20, `docs/QUESTIONS.md:35`).
- (a) **A printable page**: date, analyte names, LOINC codes, preparation, the sentence "This is my own list of tests. It is not a prescription or a referral.", no laboratory, no brand, no price.
- (b) Also a file (PDF) made on the server. Needs a library and a licence check.
- (c) Also the names in the language of the laboratory's country, from the LOINC linguistic variants the instance imported.
Recommended default: **(a)**; (c) when the language work of M13 is done. Please check the legal wording for Italy: in some places a laboratory asks for a prescription for some tests, and the page must not look like one.

**M05-Q23 · Which results move the plan, and which date counts?**
- States: the completeness view excludes `disputed` and `retracted` and keeps `entered` (`backend/core/completeness.py:24-27`; `backend/core/phenoage_binding.py:44-46`). Default: **the same rule**.
- Date: default **the collection date; else, for a get-based import, the entry date kept with the result** (`backend/core/models.py:477`; Q101, `docs/QUESTIONS.md:292`); **else the report date; a result with none sets no due date and the plan says "an undated result exists"**.
- Should a result that was only `entered` (not confirmed) move a safety due date? Default: **yes**, because the person's own view is not an aggregate (as Q79, `docs/QUESTIONS.md:244`).

**M05-Q24 · Measures the owner declares: cadence, baseline, optional deep-dives.**
A measure is a LOINC code and a purpose (`backend/protocols/facets.py:214-225`). The panel formula also has "optional deep-dives" (`openspec/specs/measurement-planning/spec.md:9-10`).
- Two optional keys on a measure: `interval_days` (the owner's own cadence, a whole number of days) and `optional` (a deep-dive: never a safety signal). Default: **add both**.
- A measure with purpose `baseline` is asked once and is met by any valid result; it is never Overdue in M05, because the mandatory baseline is M08's gate (`openspec/specs/safety-guardrails/spec.md:9-23`). Default: **yes**.
- A declared measure with no `interval_days` is in the panel with "no cadence declared". Default: **yes; nothing is assumed**.

**M05-Q25 · Where the safety rule lives.**
The domain model has one entity, SafetyRule: "if you take X, monitor Y with cadence Z; alert threshold W" (`docs/hackingbiology-project-spec.md:156`). M05 needs X, Y, Z; M08 needs W and the alerts. The catalog requirement already asks for "associated safety markers" per substance (`openspec/specs/interventions-and-catalog/spec.md:38-43`), left out of M03 (`openspec/changes/m03-interventions-protocols/tasks.md:9`).
- (a) **One model `SafetyRule` in the `substances` app, created now with the monitoring fields; M08 adds the alert fields to the same model.**
- (b) A `MonitoringRule` in the planning app now, and a separate `SafetyRule` in M08 that points to it.
- (c) Wait for M08 and show the safety part of the panel as a recorded demo stub.
Recommended default: **(a)**: one entity, no cycle between the planner and the guardrails, and the catalog requirement is met.

**M05-Q26 · Projected dates in the year view.**
The next due date is computed. Later dates can only be projected by repeating the interval, assuming each test is done on its date.
- (a) **Show them, marked "projected", in the year view and the table only.**
- (b) Show only the next due date of each analyte.
Recommended default: **(a)**; the mark and one sentence explain the assumption.

**M05-Q27 · The Study overlay before M06 exists.**
The overlay is required here (`openspec/specs/measurement-planning/spec.md:44-49`); the Study and its timepoints are M06.
- (a) **M05 builds the plan-source interface and the overlay, tested with a test source. The demo shows the overlay when the M06 slice registers the Study source**; until then the feature is listed as "shown from M06" in the walkthrough and z1 keeps that one item open.
- (b) A demo stub in M05 returns recorded timepoints for the researcher persona (`DEMO-STUB`, `backend/demo/stubs.py`), replaced by M06.
Recommended default: **(a)**: recorded timepoints written before the Study exists would have to be invented twice.

## Group C — the demo

**M05-Q12 · The demo protocols must be running.** (blocks every demo task)
Today a persona's protocol is a Draft with no level and no version (Q1445, Q1446, `docs/QUESTIONS.md:675-677`), so nothing is due and no intervention is active. `load_demo` must also give each intervention a typed cadence, a catalog link and, for one persona at least, a phase.
- Level per persona: (a) **Fabio names it** (for example `medical` for the person on a clinician-guided protocol, `research` for the researcher; the self-tracker to be chosen); a `research` level also logs the activation acknowledgment in the demo user's name (`backend/protocols/services.py:273-285`). (b) No level, and the demo stays without a running protocol.
- Cadence: default **derived by code from the closed frequency wording of the therapy** (`backend/demo/extract.py:78-83`): "daily" and "twice daily" become the daily mode with one or two times a day, "every other day" an interval of two days, "weekly" an interval of seven days. No other wording is read.
- Catalog link: default **the registry substance the loader already matched** (`backend/demo/load.py:300`).
- Phase: default **declared for the personas by the same answer as the level** (a word per persona, not a number).
- First tracked day: `load_demo` creates the protocol on the day it runs, so nothing would be due before that day. Default: **a demo-only service sets the first tracked day back by the length of the generated log** (M05-Q13); it refuses to run outside demo mode.
- Planner settings of the personas (pooling horizon, lead time): default **the product default of M05-Q11; with zero, "Fewer needles" is shown only for analytes due on the same day**.
Recommended default: **(a)** with the derived cadence, the matched link and the backdated first day. Blocks: l1, l2, l3, l4, z1.

**M05-Q13 · How are the personas' marks, wellness checks and appointments produced?**
They are not values of a post and not samples of a distribution, the two kinds the demo rules know (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:41`). They are records of what a person did in the app.
- (a) **Generated by a documented rule at load time**, from the fixed seed (`docs/DEMO-DATA.md:137`) and the load date, for a stated number of days back; owned by demo users; never attributed to a post; described in `docs/DEMO-DATA.md` and named as generated in the walkthrough. One sentence is added to the x05 delta so the rule is specified.
- (b) As (a), and each generated row also gets a provenance row of a new kind `generated` (a change to `demo.DemoProvenance` and to the dataset check).
- (c) Nothing is generated; the operator logs by hand on staging. Lost at each nightly reset (x05 a4c).
The rule itself needs choices that are Fabio's, not the drafter's:
1. The pattern of marks per persona. Proposal in words: the person on a clinician-guided protocol marks every intake `done`; the self-tracker's marks are drawn evenly among the four states and "not marked", so that every state and the "nothing marked" case are visible; the researcher marks `done` except on days the rule names. Please confirm or replace.
2. The wellness scores: drawn evenly from 1 to 5 with the seed. The sleep duration needs a lowest and a highest value: **please give them**; until then generated checks hold no sleep duration and the feature is shown by one check entered by hand in the walkthrough.
3. The number of days generated: default the longest window the cadence code allows, `MAX_WINDOW_DAYS` (`backend/core/cadence.py:19`), so that M06 and M09 have a year of daily data.
4. Appointments: one closed appointment for each lab report date of the persona, linked to that report, and one open appointment on the date of the next proposed draw. No place is generated.
5. Declared measures: each analyte of the persona's lab series becomes a declared measure whose interval is the spacing of that persona's own report dates, labelled "declared by the demo persona". This lets the planner show due dates, Overdue, pooling, the lab request and the calendar without any platform rule.
Recommended default: **(a)** with points 1 to 5 as written. Blocks: l2, l4, z1.

## Group D — cross-cutting

**M05-Q14 · FHIR and OMOP targets for the new resources.**
No repository document maps a wellness check, an adherence summary, a plan, a lab request or an appointment. The contract therefore says `x-mapping: none` for each, as M04 did (Q1820, `docs/QUESTIONS.md:812`). What the repository has read: PlanDefinition is "a pre-defined group of actions" with `timing[x]`, and CarePlan has `activity` and `period` (`docs/ecosystem/m03-interventions-protocols.md:77`).
Candidates to read at the source before anything is written (task a1; names from general knowledge, not verified in this draft):
- wellness check → FHIR `Observation`; OMOP `OBSERVATION`;
- adherence of a period → FHIR `Observation`, or no export at all, since each intake is already an administration;
- the computed plan → FHIR `CarePlan` (a person's running plan) built from the rules as `PlanDefinition`;
- lab request → FHIR `ServiceRequest`;
- appointment → FHIR `Appointment`;
- safety rule → FHIR `PlanDefinition` action with a timing.
Options: (a) **`x-mapping: none` now; a mapping task per resource after the scan, each citing the page it read**; (b) map before the pages are built.
Recommended default: **(a)**. Also: which code would identify "mood", "energy" and "sleep quality"? None is written until one is fetched from its source and cited (as Q149, `docs/QUESTIONS.md:389`).

**M05-Q20 · Engineering bounds (not measured, not scientific).**
All reuse constants that exist: list reads of at most 31 days (`backend/protocols/therapy_schedule.py:22`); marks from 366 days back to one day ahead (`backend/protocols/nutrition.py:44-47`); series and year reads of at most 366 days (`backend/core/cadence.py:19`); notes of at most 500 characters (`backend/protocols/nutrition.py:43`); 60 requests a minute for each new rate scope, as the existing scopes (`backend/biohackit/settings.py:252-266`); the horizon and the lead time at most 366 days. A cap on stored appointments per user is chosen in task i3 and recorded there, as Q211 did. Are these acceptable?

**M05-Q21 · What becomes public later, and what never does.**
The posture is public by default with per-item withholding (`openspec/project.md:19-20`). This change publishes nothing. For M09 and M12 please decide now what is structurally never public, so that no code path is written for it:
- (a) **Never public: the wellness note, the place and note of an appointment.** Public by default with the protocol: the intake adherence counts of that protocol (the Evidence Badge shows "adherence 91%", `openspec/specs/community-and-social/spec.md:60`). To be decided with M09: the wellness scores and sleep duration, and the plan with its Overdue.
- (b) Everything of M05 follows public-by-default.
- (c) Everything of M05 stays private unless the owner opts in.
Recommended default: **(a)**. Mood and sleep are health data of a sensitive kind; an Overdue shown in public could shame a person into silence, or could be the harm-reduction signal the project wants. That choice is yours.

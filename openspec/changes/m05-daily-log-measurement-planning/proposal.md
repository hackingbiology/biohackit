# M05 — Daily log, adherence and measurement planning

Status: written 2026-12-29. **Code starts only after Fabio approves `docs/review/m05-overview.md`.** Ticket: #669.

## Why
- **Nothing is ever due.** `generate_intake_events` (`backend/protocols/intake.py:29`) is called only by tests, and an intervention has no typed schedule (`backend/protocols/facets.py:167`). A person who activates a protocol sees an empty daily log.
- **No adherence figure, no wellness check, no planner.** None of them has a model, a route or a page.
- **Today leaves measurements out** "until M05 exists" (`backend/protocols/today.py:9`).

## What changes
1. An intervention gets a typed schedule, a catalog link and a phase. What is due is computed from the protocol versions; only marks are stored.
2. `/today` and `/intakes`: real due intakes, marks that can be cleared, measurements to do.
3. `/log/wellness` and `/log/history`: the daily check, and each day with its adherence.
4. `/planner`, with calendar and year: what to measure, when, why, and what could not be checked.
5. `/planner/draws`, `/planner/request`, `/planner/appointments`: grouped blood draws, a printable list for the laboratory, appointments.

6. `/u/<name>`: anyone reads the log and the plan of a person who accepted the public posture.

**Decided by Fabio on 2026-12-29:** safety rules come from the project's evidence process, are static and are reviewed by AI; adherence has three colour bands; a test never done is "to do now", not overdue; everything in this module is public. See Q2605 to Q2610.

## Relation to the existing specifications
| Specification | What it asks | Here |
|---|---|---|
| `daily-log-and-adherence` (main) | check-off, four states, wellness check | built; three requirements refined |
| same | low adherence can be down-weighted by analytics | the figure is available as a service; the rule is **later** (M12) |
| `daily-log-and-adherence` (s01, M04) | reminders in the app | intakes, sessions and measurements; stock is M11 |
| `measurement-planning` (main) | panel, phase cadence, pooling, Overdue | built; four requirements refined |
| same | calendar, year, table | built; the Study overlay is **later** (M06) |
| `measurement-planning` (s01) | lab request, appointments | built; one rule refined: s01 closes an appointment "when the result is recorded", here it closes when the owner links the report that holds the result, because an equal date does not prove that it is the same test (Q2629). Task b8 corrects the s01 text |
| `pills-management`, `exercise-reporting`, `therapeutics-management`, `nutrition-management` | their items on the calendar | built |
| `protocols` | Overdue pauses with the protocol | built |
| `interventions-and-catalog`, `safety-guardrails` | safety markers on the substance page and in the follower's plan; curation; baseline gate; alerts | the rule table and the plan are here; the rest is **later** (M08) |
| `product-walkthrough` (x05) | contract first, demo data for each feature | tasks s2 and g1 to g3 |

## What the critique of the draft changed
Draft: `docs/drafts/2026-12-27/m05-daily-log-measurement-planning/`. It keeps the long analysis; where it differs, **this change wins**.

**Corrected**
| Draft | Problem | Now |
|---|---|---|
| New keys on an intervention restart its run | `_start_date` compares whole items (`backend/protocols/omop.py:59`), so adding a schedule or a phase would move the exported start date of the exposure, and the M09 chart spans that use the same rule | the comparison ignores the planning keys |
| The first day of an interval is optional and falls back to the start of the run | a dose change restarts the run, so "every second day" could jump to the other days | the first day is required for an interval |
| After a change during the day, every intake is again "not marked" | the person is asked to take, or mark, the same pill twice, and the export would hold two intakes | the mark is carried over and shown once |
| The demo is blocked by the missing dataset, and marks need a rule for generated records | overtaken by Fabio's decision of 2026-12-28: invented, marked personas (x05 b3c) | demo task g1 follows b3c |
| The version binding is cited at line 29 of the M03 tasks | it is line 30 (Part 2b) | the timeline of task a1 is what Part 2b needs; the binding stays in M03 |

**Cut**
| Draft | Why |
|---|---|
| Proposal, approval and retirement states for reference rows; curator role; rules on the substance page | curation is M08. Only reviewed rows are stored here, with source, quotation, origin (a person, or AI with the tool name) and AI review; it refines s01 `safety-guardrails` "Curator approval and provenance" asks |
| Separate tables for Safety Core and safety rules | one table: a Safety Core item is a rule without a substance |
| "Not before" days on a rule; structured fasting hours and wash-out days | no specification asks for them; the text of the source is shown as it is |
| Plan-source interface and Study overlay | needs M06 |
| Two settings (pooling horizon, reminder lead time) | one number, "group tests due within N days", does both |
| Routes for lab request, year, reference rows, close and reopen | the pages can use the plan, the draws and one `PATCH` |
| Appointment note, category and cancelled state | not asked by any specification; a cancelled appointment is deleted; a past one without a report asks what to do and keeps no test out of the draws |
| Edits to other open changes inside this specification task | they are done with the code that makes them true (tasks a4, b7 and b8) |

## Out of scope
Everything marked "later" above; push and e-mail; the offline queue (x03 TG-f; the new mark route can be repeated safely); schedules such as "days 1–3 of each month" (Q2631); time zones (Q2633); FHIR and OMOP export of the new records (Q2637); AI text; calendar files; booking with a laboratory.

## Rules that do not bend
- No interval, threshold, requirement, rule or LOINC code is typed by an implementer. They are stored rows with a cited source (task r1, core team) or values the owner declares.
- Tests use invented substances, codes and intervals that are visibly not real. None is copied into a seed, a default or a document.
- No new dependency, no scheduled job, no AI model.
- Ecosystem scan: `docs/ecosystem/m05-daily-log-measurement-planning.md` does not exist yet. It is task s1 and comes before any code.

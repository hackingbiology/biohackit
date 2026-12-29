# M09 — Dashboards and doctor view

Status: written 2026-12-28, approved by Fabio 2026-12-29, extended the same day (first block, adherence, public page). Tickets: #12, #669.

## Why
Lab results, ranges, completeness, PhenoAge, protocols and therapies are stored (M02–M04), but they can be read only one report at a time. A person cannot see one marker over time, what they were taking then, or hand a doctor one page.

## What changes
1. `/dashboard`: headline, quick actions, protocols with their state, marker groups with tiles.
2. `/dashboard/biomarkers/<code>`: one marker across all reports, with ranges and the interventions active at the time, as chart and table.
3. `/dashboard/clocks`: each biological-clock reading, one by one.
4. `/doctor`: choose, preview and store a protocol sheet; print or save as PDF.
5. "What to do first" at the top of the dashboard, and adherence in three colours.
6. `/u/<name>`: the public dashboard of a person.
7. Each saved sheet has a plain public address: the doctor opens it without password or account.

## Relation to the existing specifications
| Specification | What it asks | Here |
|---|---|---|
| `dashboards-and-doctor-view` (main) | groups with reasons, efficacy and safety in one tile, headline, clocks, doctor sheet | built; three requirements refined |
| same | literature vs observed, cohort comparison, percentile | **later**: needs M07 and M12 |
| same | dashboard visible to the public | built (Q2608 replaces Q2602) |
| `dashboards-and-doctor-view` (s01) | quick actions, trend alerts, intervention timeline, sharing link | built |
| `biomarkers-and-labs` | completeness, three separate ranges, clocks in dashboards | reuses the M02 code |
| `statistical-methodology` | flag laboratory changes, no trend from two results | built |
| `scientific-method-and-evidence` | value, uncertainty, provenance and evidence level on each number | measured values say "uncertainty not reported"; derived numbers need an uncertainty or are not shown |
| `protocols` | state shown in dashboards | built (new requirement) |
| `safety-guardrails` | "consult a physician" opens a ready sheet | the sheet is built; the alert with a life cycle is M08 |
| `management-and-delegation` | assigned manager shown on the dashboard | **later**: M11b |
| `measurement-planning`, `daily-log-and-adherence` | overdue, adherence, wellness series | overdue, to do now and adherence come from M05 through a port; until M05 is merged the page states days since the last result. Wellness series on a chart: **later** |
| `product-walkthrough` (x05) | contract first, demo data for each feature | tasks s2 and g1 to g3 |

## Out of scope
Everything marked "later" above; AI text; e-mail or push; a server-made PDF file; upload of measured clocks; a composite index per organ; link to a whole profile; FHIR document. The long draft `docs/drafts/2026-12-27/m09-dashboards-doctor-view/` keeps the analysis for those parts. Where it differs from this change, **this change wins**.

## Rules that do not bend
- No range, threshold, trend rule, clock uncertainty, group or LOINC code is typed by an implementer. They are stored rows with a cited source (task r1, done by the core team).
- No new dependency. No AI model. Nothing from the LOINC table is committed; tests use synthetic codes.
- Ecosystem scan: `docs/ecosystem/m09-dashboards-doctor-view.md` is task s1 and comes before any code.

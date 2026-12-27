# M08 Safety Guardrails — Questions for Fabio (DRAFT)

Format of `docs/QUESTIONS.md`: date · module · question · default taken (work continues with the default). Numbers here are local (`M08-Q…`); task a1 appends them to `docs/QUESTIONS.md` under the next free numbers. Each question gives the options and a recommended default. A default is not a decision.

Source names in M08-Q1 to M08-Q4 and M08-Q24 that are not followed by a repository path were recalled without a fetch. They are candidates for the scan (task a2), which must read each one's terms before anything is stored. No number is proposed anywhere in this file.

## A. Where the safety knowledge comes from (blocks group K)

**M08-Q1 · Sources of the three dose limits.** The dose check needs, per substance, a usual therapeutic dose, a tolerable upper limit and a maximum reported in the literature (`openspec/specs/safety-guardrails/spec.md:32-33`). None is stored and Q126 asked where they come from (`docs/QUESTIONS.md:342`).
- Options: (a) one kind of source per limit: for nutrients, the upper intake levels published by a food-safety or nutrition authority; for medicines, the approved product label of a medicines agency (the data-standards spec already names AIFA for drugs, `openspec/specs/data-standards-and-typing/spec.md:10`); for the maximum reported, a primary study with its PubMed id, found through an Evipedia review; (b) only limits found in Evipedia reviews; (c) Fabio's own list with citations.
- Recommended default: (a), each row with source, locator and verbatim quote; where two authorities differ, both rows are stored and shown (M08-Q12). Please name the authorities you accept and say whether the limit for a medicine may come from a label of any agency or only of named ones.

**M08-Q2 · Sources of the monitoring rules, and the first set.** A safety rule says which marker to monitor for which substance, and optionally a cadence and an alert bound (`docs/hackingbiology-project-spec.md:156`). The project spec lists rapamycin, metformin, statins, GLP-1, testosterone and senolytics as the first compounds to cover (`docs/hackingbiology-project-spec.md:382`).
- Options: (a) the monitoring section of the approved label, plus clinical guidelines where a label is silent; (b) Evipedia reviews (risk and benefit section) as the starting point, each claim traced to its primary source; (c) rules written by the project's clinical advisers with citations.
- Recommended default: (b) to find candidates, (a) as the cited source of the row; first set = the six groups of the project spec plus every substance in the demo personas. Off-label compounds with no label monitoring get a row only when a cited study or guideline states one; otherwise they stay "not checked". Please confirm the first set.

**M08-Q3 · Sources of interactions.** The project spec says DrugBank has excellent coverage under a commercial licence, that open alternatives (DDInter, high-priority interaction lists) cover less, and that supplements will need own curation, LLM-assisted, with community contributions and a declared confidence (`docs/hackingbiology-project-spec.md:313`).
- Options: (a) own curation only, row by row from labels and primary studies; (b) import an open interaction dataset after the scan confirms its licence allows storing and redistributing it under AGPL and open data, each imported row entering as a proposal; (c) a commercial licence.
- Recommended default: (a) now; (b) only as proposals, never live without a curator; (c) no. Please say whether a commercial source is excluded for good.

**M08-Q4 · Sources of critical values.** `SafetyThreshold` rows need a cited source (`backend/terminology/models.py:194-195`); none exists, and Q11 found no open range dataset (`docs/QUESTIONS.md:72`). Critical-value lists are, as far as recalled, set by each laboratory, so two sources will often differ.
- Options: (a) a published critical-results list of a laboratory-medicine body; (b) the list of one named laboratory; (c) thresholds stated in the monitoring rules only (per substance), no general list.
- Recommended default: (a) where one exists with a licence that allows it, else (c); every row keeps its source and all are shown (M08-Q13). Please name a list you trust.

**M08-Q5 · Who curates, and under which rules.** s01 asks for a named curator (`openspec/changes/s01-spec-discovery/specs/safety-guardrails/spec.md:16-25`); Q17 asked who counts as an expert and Q16 which licence each artefact has (`docs/QUESTIONS.md:47-49`).
- Options and recommended defaults, one by one: (1) permission: a separate permission `safety.curate`, not plain staff (recommended), or every staff member; (2) second person: the approver is never the proposer (recommended), or one curator is enough on a small instance; (3) curator's name: kept on the row after the curator's account is erased, so the row stays live (recommended; the opposite of Q123 for synonyms, because a guardrail must not switch off silently), or the row is suspended until re-approved; (4) licence of the curated knowledge base: please name it (the R1 dataset is planned as CC BY 4.0, `docs/ROADMAP.md:78`); (5) who the first curators are.

## B. The gate

**M08-Q6 · Which activations pass the gate.** The main spec says "a copied/followed protocol" (`openspec/specs/safety-guardrails/spec.md:10`).
- Options: (a) every move to Active: copy, written from scratch, resume, and a substance added to an active protocol; the already-running import is not blocked for baseline and records the gap; (b) copies only, as literally written.
- Recommended default: (a). With (b), retyping a protocol instead of copying it skips the baseline.

**M08-Q7 · How old may a baseline value be.** A value from years ago is not a baseline, but a maximum age is a number nobody has cited.
- Options: (a) no limit unless the rule states one with its source; the gate shows the date of the value used; (b) one platform-wide maximum age that you set, as an operating rule of the platform; (c) the value must be dated after the protocol was created or copied.
- Recommended default: (a). If you prefer (b), please give the number and say that it is a platform rule, not a clinical claim.

**M08-Q8 · Which results count as recorded.** States are `entered`, `user_confirmed`, `source_verified`, `disputed`, `retracted` (`backend/core/models.py:201-213`).
- Options: (a) any state except `disputed` and `retracted`, as for the other personal views (Q79 point 3); (b) only `user_confirmed` and above, so a value read by an AI model and never checked (Q92) cannot open the gate.
- Recommended default: (a), with the state shown beside the value and an AI-read value named as such. (b) is stricter and costs one click per value.

**M08-Q9 · An item the catalog does not recognise, or a substance with no reviewed row.**
- Options: (a) "not checked", said in words, named in a statement the user accepts, queued for review; activation is not blocked; (b) activation is blocked until staff resolve the name; (c) blocked for copies, not for a protocol the user wrote.
- Recommended default: (a). With (b) a person documenting what they already take waits days and leaves.

**M08-Q10 · Does the catalog name of a substance resolve for safety.** M03 resolves only reviewed synonyms, not the substance's own name (Q118, `docs/QUESTIONS.md:326`); the demo loader stores the catalog name as the item name.
- Options: (a) for safety, an exact match on the catalog name of exactly one substance resolves, and a substance without an external code resolves too; (b) the M03 rule unchanged; then every substance needs a reviewed synonym equal to its name.
- Recommended default: (a), and consider the same change for M03 so one rule holds everywhere.

**M08-Q16 · Wording, translation and legal review of the statements.** Q129 left the heightened wording and its translation open (`docs/QUESTIONS.md:348`); the project spec asks for a legal opinion before public launch (`docs/hackingbiology-project-spec.md:266`).
- Options and recommended defaults: (1) one checkbox per statement (recommended) or one for all; (2) statements translated to Italian and Chinese now and never shown in English to a user of another language (recommended) or English with fallback; (3) the standard statement text: please write or approve it; this draft fixes only its key and what it must name (the protocol, the source of a copy, that the platform gives no medical advice); (4) a legal review of every statement and alert template before the public beta (recommended as a launch condition).

**M08-Q17 · Resume from Paused.** Q128's default asks for the acknowledgment again (`docs/QUESTIONS.md:346`).
- Options: (a) ask again and write a new gate record, with the baseline re-read (it passes unless a rule was added meanwhile); (b) once per protocol is enough.
- Recommended default: (a).

**M08-Q26 · Protocols already active, and the already-running import.**
- Options for protocols active on the day the gate ships: (a) keep them active, write no gate record, list missing baselines as open findings (recommended); (b) pause them until the owner passes the gate.
- Options for the already-running import: (a) not blocked for baseline, statement names the declared start date and each missing marker (recommended); (b) blocked like any other activation.

**M08-Q29 · Is the Safety Core part of the required baseline.** The panel formula starts with a Safety Core of analytes (`docs/hackingbiology-project-spec.md:188`; `openspec/specs/measurement-planning/spec.md:9-10`), which no cited list defines yet.
- Options: (a) required baseline = rule markers plus the protocol's baseline measures; the Safety Core is added by a setting once M05 defines it with a source; (b) the Safety Core is required from the first day (then it must be defined before the gate ships); (c) never part of the gate.
- Recommended default: (a).

**M08-Q30 · How much knowledge before the gate is offered to real users.** With an empty knowledge base the gate asks only for statements, and every item reads "not checked".
- Options: (a) a launch condition: the first set of M08-Q2 is curated before the public beta; (b) ship as soon as the machinery works; (c) (a) plus a public coverage figure (substances with reviewed rows out of substances in use) on `/safety/kb`.
- Recommended default: (c).

## C. Dose check

**M08-Q11 · Which levels need a confirmation.** The scenario asks for confirmation at "potentially toxic" (`openspec/specs/safety-guardrails/spec.md:36-38`).
- Options: (a) "above upper limit" and "potentially toxic" need a logged statement at activation; "outside common use" is shown only; (b) all three; (c) only the highest.
- Recommended default: (a). A draft is never blocked in any option.

**M08-Q12 · Several cited limits of the same kind.** Two authorities often publish different limits.
- Options: (a) the lowest decides the level and every row is shown with its source; (b) a curator marks one row as preferred; (c) no level, as M02 does for several thresholds (Q82 point 4).
- Recommended default: (a); it follows "where sources disagree, show the range of the evidence" (`docs/ROADMAP.md:75`) and fails on the careful side.

**M08-Q14 · Typed frequency.** A per-day limit needs the number of administrations per day, and an item's schedule is free text (`backend/protocols/facets.py:171-172`); the typed cadence is not stored on the item (`backend/protocols/intake.py:26-33`).
- Options: (a) the frequency is typed from the `cadence` key that the parallel M05 draft adds to an item (`docs/drafts/2026-12-27/m05-daily-log-measurement-planning/proposal.md:53`), and, for an item without it, only from the four closed words of `backend/demo/extract.py:78-83`; anything else is "not checked: frequency not typed"; (b) M08 adds its own frequency field to the item; (c) the dose check asks the user for the frequency each time.
- Recommended default: (a). It makes the per-day comparison depend on M05's typed keys being built; please confirm that M05 keeps them.

**M08-Q27 · How numbers are written.** "100,000" and "100.000" read differently in English and Italian, and this check exists to catch an extra zero.
- Options: (a) the stored decimal string, no grouping, a point as decimal separator, in every language; (b) locale formatting; (c) a thin space between groups of three digits in every language.
- Recommended default: (a); (c) is acceptable if you find long numbers hard to read.

## D. Interactions and alerts

**M08-Q13 · Several safety thresholds for one analyte.** M02 shows no threshold when several rows exist (Q82 point 4, `docs/QUESTIONS.md:252`).
- Options: (a) every row is evaluated, any crossing raises one alert that lists all, and the M02 display is changed to show all rows; (b) keep M02's rule: no alert when rows disagree; (c) a curator marks one row as the one in force.
- Recommended default: (a). It needs a small change in the three-ranges view, outside this capability.

**M08-Q15 · Vocabulary of interaction confidence.** The spec asks for a declared confidence (`openspec/specs/safety-guardrails/spec.md:41-45`).
- Options: (a) the project's own evidence hierarchy (controlled trial, observational, N-of-1, anecdote: `openspec/specs/scientific-method-and-evidence/spec.md:19-25`) or "not determinable", plus the source's own severity and grading words kept as text; (b) the grading that M07 defines, once it exists; (c) the source's words only.
- Recommended default: (a) now, replaced by (b) when M07 is built. A claim that rests on a label or on a mechanism alone has no place in the hierarchy and is stored as "not determinable" with the source's words.

**M08-Q19 · Who sees safety records.** The posture is public by default for profiles, protocols and outcomes (`openspec/project.md:19`).
- Options: (a) alerts, gate records, acknowledgments and dose findings are owner-only; they appear on the doctor sheet the owner shares; open data is decided in M12; (b) public by default like outcomes; (c) the owner chooses per record.
- Recommended default: (a). A public "critical value" label on a person is stigmatising, and the underlying values are already public where the owner published them.

**M08-Q22 · Thresholds relative to a reference limit or to the baseline.** Monitoring advice is often written as a multiple of a reference limit or as a change from baseline.
- Options: (a) store such a threshold as text on the rule, shown and not evaluated; (b) build typed relative thresholds now; (c) leave them out.
- Recommended default: (a); (b) as a later change once reference ranges per laboratory are stored (Q82).

**M08-Q23 · Interactions beyond a pair of substances.** Class-level interactions, contraindications by condition, food, and genotype (M10).
- Options: (a) pairs of substances only in this change; (b) add class-level rows now, keyed on a class vocabulary (ATC is not stored, Q106).
- Recommended default: (a).

**M08-Q25 · How a critical alert reaches the user.** Reminders are in-app only until each other channel has its own consent and an approved dependency (Q144, `docs/QUESTIONS.md:378`).
- Options: (a) in-app only: the Today line and `/safety`; (b) e-mail for urgent alerts, with consent asked at onboarding and no health value in the message; (c) Web Push.
- Recommended default: (a) now and (b) as the first follow-up change. Risk of (a): a user who does not open the app does not see the alert; it appears when they store the result, so they are in the app at that moment.

## E. Escalation, delegation, standards

**M08-Q18 · The sheet behind an escalation.** The doctor sheet is M09 (`openspec/specs/dashboards-and-doctor-view/spec.md:46-52`) and is described as a public link and a PDF.
- Options: (a) M08 asks M09 for a sheet prepared privately; the public link exists only when the owner shares it; before M09 has a generator the escalation says the sheet could not be prepared (a demo stub answers in demo mode); (b) M08 builds a small printable safety page of its own now; (c) the sheet is published automatically on escalation.
- Recommended default: (a). (c) would publish health data without an act of the owner.

**M08-Q20 · Who accepts the statements when a manager assigns a protocol.** Open in the delegation spec (`openspec/specs/management-and-delegation/spec.md:49`).
- Options: (a) only the person who will take the substances; a protocol assigned by a manager stays inactive until that person passes the gate; (b) the manager may accept for the managed user; (c) both must accept.
- Recommended default: (a). Nothing is built for this in M08; the gate record already names its actor.

**M08-Q24 · FHIR and OMOP mapping of safety records.** The contract rule is that a mapping is written only when the repository states it (Q1621, `docs/QUESTIONS.md:734`), and FHIR is learn-from only until Q55.
- Options: (a) `x-mapping: none` for every M08 schema now; the scan studies candidates (recalled, not fetched: FHIR DetectedIssue or Flag for an alert, Consent for an acknowledgment, MedicationKnowledge for a dose limit, ObservationDefinition for a threshold, PlanDefinition for a rule; no OMOP table is known to fit an acknowledgment); (b) write mappings in this change.
- Recommended default: (a).

## F. Knowledge base packaging and seams

**M08-Q28 · Where the knowledge base lives.**
- Options: (a) reviewed seed files in the repository are the primary copy; every instance loads them; the hosted instance curates in the browser and exports; (b) database of the hosted instance only; other instances start empty; (c) a separate data repository with its own releases.
- Recommended default: (a) now; (c) when the data outgrows the code repository. With (b), a desktop instance has silent guardrails.

**M08-Q31 · One safety rule table: where it lives and which review rules it follows.** Measurement planning computes the panel from the safety-rule markers of active substances and links Overdue to the rule (`openspec/specs/measurement-planning/spec.md:9-15`, `:32-38`). The parallel M05 draft creates `SafetyRule` in the existing app `substances`, with monitoring fields and approved rows only, and expects M08 to extend it (`docs/drafts/2026-12-27/m05-daily-log-measurement-planning/proposal.md:64`, `:86`, `:92`, `:152`). This draft describes the same table under a new app `safety`, with immutable revisions, a locator, a verbatim quote and the curation queue.
- Options: (a) one table in `safety`, created by whichever module is built first, with M05's monitoring fields and M08's baseline, alert, revision and citation columns; one curation queue for every cited safety row, the Safety Core items of M05 included; (b) one table in `substances` as M05 drafts it; M08 adds its columns by a migration and its queue approves rows of that table; (c) two tables.
- Recommended default: (a) or (b), not (c). The place matters less than two rules that must hold in either: a live row is never edited in place, and every number carries its quoted source. Please choose the place, and say whether M05's approval and M08's queue may be the same mechanism.

## G. Demo

**M08-Q21 · Demo records for this module.** No demo dataset is committed yet (`docs/DEMO-DATA.md:8-14`), demo protocols stay drafts with no level because a level is chosen by a user (Q1445, `docs/QUESTIONS.md:675`), and demo values may come only from public posts or their distributions (x05 spec, "Personas are built deterministically from extracted records").
1. State and level of the persona protocols. Options: (a) you name them once in the persona file: the self-tracker holds a draft copy, the clinician-guided persona a medical-level protocol imported as already running, the researcher a research-level active protocol; the loader then activates through the gate as that demo user; (b) all stay drafts and the gate is shown only by the walkthrough's own clicks. Recommended: (a); it is also what the daily log (M05) needs.
2. The examples of "The extra zero". Options: (a) typed in the builder during the walkthrough, never stored; (b) stored as one item of a persona draft, with a new demo provenance kind that quotes `openspec/specs/safety-guardrails/spec.md:36-38`. Recommended: (a); (b) needs a change to the x05 rule that demo values come from posts.
3. A feature that no persona record triggers (a critical value, an interaction, a dose level). Options: (a) the coverage command reports it and you decide case by case: crawl further sources (Q844), or accept that the feature is shown by the walkthrough and the tests only; (b) allow one constructed record per feature, labelled as constructed. Recommended: (a). No value is constructed without your decision.

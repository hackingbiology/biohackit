# M06 — open decisions for Fabio (DRAFT)

> Numbering is local to this draft (M06-Q01 … M06-Q24). Global Q numbers are assigned when the
> questions are appended to `docs/QUESTIONS.md` (task `s1`). Format of each entry: what was found,
> the options, the recommended default (the one this draft is written on; work continues with it),
> and what waits for the answer. No entry proposes a clinical or statistical number: where a number
> is needed, the options say who or which source supplies it.

Blocking a computed read-out: **M06-Q01**, **M06-Q03**, **M06-Q18**. Blocking the label
"distributed trial": **M06-Q08**, **M06-Q09**. Everything else has a working default.

---

## A. Sources of numbers

**M06-Q01 · Where do analytical and biological variation values come from?**
The change between two lab results can be judged only against the analytical variation of the
assay and the within-subject biological variation of the analyte
(`openspec/specs/statistical-methodology/spec.md:28-38`). The repository holds no such value and
names no source (searched `backend/`, `docs/`, `openspec/`). A candidate known to the drafting
model, not verified: the biological variation database of the European Federation of Clinical
Chemistry and Laboratory Medicine. Its terms of use were not read.
- A. Task `s2` reads the terms of that database. If they allow storing values with attribution,
  the rows for the analytes in use are loaded with it as Source.
- B. Rows are taken analyte by analyte from primary publications, each cited (slower, always
  allowed).
- C. No source is approved: every lab comparison stays "not determinable".
- **Recommended default: A, with B for any analyte the database lacks or if its terms forbid
  storage.** Until an answer, C is what the software does.
- Waits: every computed read-out and series judgement; task `i3`.

**M06-Q02 · May a general analytical specification stand in for a laboratory's own value?**
Laboratories rarely publish the analytical variation of each assay. Sources of biological variation
usually publish, next to it, an analytical performance specification derived from it.
- A. Only a value stated by the laboratory itself is used; otherwise "not determinable".
- B. A general sourced specification is used when the laboratory's own value is not stored, and
  the result says so as an assumption (`design.md` D7, 3.1).
- C. Biological variation alone is used and analytical variation is ignored.
- **Recommended default: B.** A leaves almost every read-out not determinable; C understates the
  noise, so it would call noise a change.
- Waits: the selector of task `b2` (already written for B).

**M06-Q03 · Which level do intervals use by default?**
An interval needs a level. The repository states none. The plan stores the level the owner
declares; a published default would only pre-select it.
- A. Fabio names one default level.
- B. No default: each owner declares the level of each Study, and the personal series page shows
  no judgement until a default exists.
- C. The default is the level that the approved source of M06-Q01 uses for reference change
  values, recorded by task `s3` with its citation.
- **Recommended default: C, and A if that source states none.** Until then B.
- Waits: the series page judgement (task `d1`); the pre-selected value in the builder.

**M06-Q08 · What is the adherence floor?**
It is one of the six criteria of a distributed trial
(`openspec/specs/scientific-method-and-evidence/spec.md:28`) and one informativeness check. The
spec gives 35% and 95% only as an example of a low and a high contribution
(`openspec/specs/daily-log-and-adherence/spec.md:36-38`); it sets no floor. How adherence is
computed is for M05.
- A. Fabio sets a value.
- B. The value is taken from a cited convention for adherence in trials, found and recorded by
  task `s3`.
- C. No floor: adherence is shown, and the criterion becomes "adherence was recorded".
- **Recommended default: B, with A if no citable convention is found.** Until then the parameter
  is unset: the criterion is "not evaluable" and the check is not passed.
- Waits: task `j1`; the label "distributed trial".

**M06-Q09 · What is the minimum cohort size for a distributed trial?**
Named by the same requirement; no value in the repository. `analytics-and-open-data` will need its
own minimum to guard against re-identification (`openspec/specs/analytics-and-open-data/spec.md:43-49`),
also not set.
- A. Fabio sets a value for the trial bar.
- B. The trial bar reuses the re-identification minimum, once that is set.
- C. No fixed size: a planned size per Study, declared in its analysis plan.
- **Recommended default: A, never below the re-identification minimum.** Until then unset, so no
  Study is labelled a distributed trial.
- Waits: the label "distributed trial"; nothing else.

**M06-Q13 · Minimum number of points for a trend, and of observations per period?**
The spec forbids a trend from two measurements
(`openspec/specs/statistical-methodology/spec.md:54`) and names no minimum. Q25 already asks the
same for trend alerts (`docs/QUESTIONS.md:13`).
- A. Fabio sets both.
- B. Each is taken from a cited source recorded by task `s3` (for the trend, also what get-based
  does at a pinned commit, as Q25 suggests).
- C. Both stay unset until M09 (trend) and task `j3` (dispersion) need them.
- **Recommended default: C now, B when needed.** Unset means "not determinable" naming the
  parameter.
- Waits: nothing in the first slice.

---

## B. Study rules

**M06-Q04 · May a result collected before registration serve as the baseline?**
The spec says endpoints are "declared before T0" (`openspec/specs/studies-nof1/spec.md:10`). A
person often has a fresh result and designs the Study around it.
- A. No: a baseline counts only if collected after registration (strict reading).
- B. Yes, with a visible label "baseline known at registration", a declared regression-to-the-mean
  threat, and no credit for the criterion "pre-registered endpoint".
- **Recommended default: A**, because B changes the meaning of a resolved requirement. B is the
  friendlier option and costs one label and one failed check; say if you prefer it.
- Waits: nothing; the default is in the delta as a `DECISION`.

**M06-Q05 · May a Study start without a community thread?**
Pre-registration is "mandatory and takes the form of a community proposal"
(`openspec/specs/studies-nof1/spec.md:35`). Posting to the forum is M12; a self-hosted instance may
have no forum at all (`docs/ROADMAP.md:21`).
- A. Where a forum is configured, the start waits for the thread address the owner records; where
  none is configured, the Study may start, is labelled "registered on this instance only" and gets
  no credit for the criterion "pre-registered endpoint".
- B. Never without a thread: a self-hosted instance without a forum cannot run a Study.
- C. Always allowed; the thread is optional everywhere.
- **Recommended default: A.**
- Also: should a minimum time pass between the proposal and the start, so that comments can
  arrive? **Recommended default: no enforced wait; the proposal page shows how long the proposal
  was open before the start.**
- Waits: task `c7` (written for A).

**M06-Q07 · One primary endpoint, and which correction for the others?**
- A. Exactly one primary endpoint; secondary endpoints evaluated at a level adjusted for their
  number, or declared uncorrected and labelled exploratory (`design.md` D9).
- B. Several primary endpoints allowed, all corrected.
- C. A step-down or false-discovery procedure for secondary endpoints.
- **Recommended default: A.** With A the interval shown for an endpoint is the one its outcome
  was decided on. Which of the two (adjusted or uncorrected) the builder pre-selects is the
  parameter `default_multiplicity`; **recommended: adjusted**.
- Waits: nothing.

**M06-Q10 · Are the six criteria operationalised as in `design.md` 4.6?**
The spec lists the criteria by name only. The draft defines when each is met, for example "shared
protocol version" = the protocol is published, or is an unchanged fork of a published version.
- A. As drafted.
- B. Fabio edits the table.
- **Recommended default: A.** The table is published on the method page, so it should be read
  line by line once.
- Waits: task `c12`.

**M06-Q15 · Which checks make an N-of-1 "informative"?**
The spec asks to state when an N-of-1 is informative
(`openspec/specs/scientific-method-and-evidence/spec.md:19-20`) and gives no list. The draft lists
eight checks (`design.md` 4.5) and requires all of them.
- A. All eight required.
- B. Some are advisory (shown, not required); Fabio names which.
- **Recommended default: A.** A pre/post comparison in one person is the weakest design that still
  deserves the name; a strict list keeps the word honest.
- Waits: nothing.

**M06-Q20 · Scope: other designs and look-back comparisons.**
- Crossover, withdrawal-and-reintroduction, randomised order and blinding are not in this change.
  **Recommended default: out of scope now; a later change adds phases to the same plan.**
- A before/after comparison of past data that was never registered (the case of a user who
  imports years of results) is not offered. **Recommended default: not offered as a Study or a
  read-out; the series page and, later, the dashboard timeline show the values without a
  comparison.** Say if a clearly labelled exploratory look-back is wanted.
- Estimated cost of a Study is in the project spec (`docs/hackingbiology-project-spec.md:160`) and
  left out here (`openspec/project.md:30`). **Recommended default: left to
  `procurement-and-inventory`.**

**M06-Q23 · Two Studies of the same person at the same time.**
- A. Allowed; each read-out lists the other under the confounding threat.
- B. Refused: one running Study per person.
- **Recommended default: A**, because people do change several things; hiding that would be worse
  than declaring it.

**M06-Q24 · Which calendar day does a result belong to?**
Windows are in days. A result has a collection time with an offset; the OMOP mapping uses the UTC
date (`docs/omop/measurement-mapping.md`, rules).
- A. The UTC date.
- B. The date in the person's time zone (no time zone is stored on the profile today,
  `backend/accounts/models.py:64-77`).
- **Recommended default: A**, until a time zone is stored.

---

## C. How numbers are shown

**M06-Q11 · Measured values without a stated uncertainty, and the calculated ratios.**
The scenario "A number without its confidence is not shown" marks as not determinable any value
that lacks one of the four attributes
(`openspec/specs/scientific-method-and-evidence/spec.md:48-51`). No lab result has a stored
uncertainty, so a literal reading hides every result.
- A. As in the MODIFIED requirement of this change: a measured value is always shown as reported,
  with "uncertainty: not stated"; a computed statement (effect, trend, percentile, index,
  aggregate) is withheld when incomplete.
- B. Literal reading: nothing without all four.
- **Recommended default: A.**
- The calculated ratios (`frontend/src/components/CalculatedMarkers.tsx`,
  `backend/core/calculated_markers.py`) are quotients of two measured values, shown today without
  uncertainty. Under A: (i) treat a ratio as a conversion of measured values and show it with
  "uncertainty: not stated"; (ii) treat it as a computed statement and withhold it until an
  uncertainty method exists. **Recommended default: (i).** Task `h6` lists every such surface.

**M06-Q12 · Three schemes for "evidence level".**
The hierarchy (controlled trial, observational, N-of-1, anecdote) ranks statements about
interventions. A single lab value is not such a statement.
- A. Three schemes, never merged: validation state for a measured value, the source's own grade
  for a reference value, the hierarchy for a statement about change (`design.md` D12).
- B. One scheme: the hierarchy for everything (a lab value would be "anecdote" or unlabelled).
- **Recommended default: A.**

**M06-Q14 · Rounding of computed values.**
The API never rounds stored values (Q2221, `docs/QUESTIONS.md:895`). A mean or an interval bound
has no natural number of digits.
- A. A value in the analyte's unit is rounded half-even to the largest number of decimal places
  among the results it was computed from (a percentage: among the variation rows used), and the
  outcome is decided on the rounded values that are shown.
- B. A fixed number of significant digits, named by Fabio or by a cited reporting guideline
  (task `s3`).
- C. Full precision in the API; the page rounds.
- **Recommended default: A.** It invents no number of digits and cannot show more precision than
  the inputs had.

**M06-Q16 · Comparing results from two laboratories.**
The spec asks for lab-relative normalisation (`openspec/specs/statistical-methodology/spec.md:34`,
`openspec/specs/analytics-and-open-data/spec.md:36-41`). That needs each laboratory's reference
range. A lab result does not store the interval printed on its report
(`backend/core/models.py:293-334`), and no range is seeded.
- A. M02 gains two optional fields per result, the interval as printed on the report, filled at
  entry and import; the lab-relative value uses them, else a stored `ReferenceRange` of that
  laboratory, else "not determinable".
- B. Only stored `ReferenceRange` rows are used (curated per laboratory).
- C. No cross-laboratory comparison at all: always "not determinable".
- **Recommended default: A as a follow-up change to M02; until it exists, B.**
- The definition of the lab-relative value itself (how a range becomes a scale) must come from a
  cited source; task `s3` records it. **Recommended default: no definition is coded before that.**

---

## D. Engineering and standards

**M06-Q06 · A statistics package?**
The first method needs only the normal quantile, which the standard library has. The method for
repeated self-tracked series (task `j3`) needs quantiles of Student's distribution.
- A. No package: task `j3` implements what it needs, tested against reference values from a cited
  table.
- B. A package (candidates to scan in `s2`: SciPy, statsmodels) as a development-only dependency,
  used in tests to cross-check our engine; nothing shipped.
- C. A package as a runtime dependency, replacing our code.
- **Recommended default: A, plus B if you accept a development dependency.** C adds a large
  numeric stack to a runtime meant for a desktop (`docs/ROADMAP.md:21`).
- Waits: task `j3` only.

**M06-Q17 · FHIR and OMOP mapping of a Study.**
No repository file maps a study, a registration, a read-out or an effect. The contract check
needs a mapping or `x-mapping: none` on every schema (`docs/CONTRACTS.md:118-131`).
- A. `x-mapping: none` on every study schema; the lab result listed in a read-out keeps the
  mapping the M02 contract states (Observation, MEASUREMENT; Q1695).
- B. Fabio names targets. Candidates known to the drafting model, to be read at hl7.org and in the
  OMOP DDL before anything is written: FHIR R4 `ResearchStudy` for the registered plan,
  `ResearchSubject` for the participant, `PlanDefinition` for the schedule; no OMOP CDM table is
  known to fit a study or an effect.
- **Recommended default: A.** Please name the resources, elements and source if B.
- Waits: task `k1` (written for A).

**M06-Q22 · Mutation gate for the engine.**
Q42 asks whether statistics modules get the same strictness (`docs/QUESTIONS.md:131`).
- A. The same: any surviving mutant needs a written reason.
- B. A minimum kill ratio.
- **Recommended default: A.**

---

## E. Publication, wording, demo

**M06-Q19 · Is a read-out public by default?**
The project is public by default (`openspec/project.md:19`), and consent must be explicit and
revocable (`openspec/changes/s01-spec-discovery/specs/accounts-and-profiles/spec.md:31-42`).
Lab originals stay private until the owner publishes them (Q62, `docs/QUESTIONS.md:191`).
- A. Two explicit acts: registering publishes the proposal; publishing the read-out is a second
  choice, invited with the same words for every outcome, never pre-selected. The registry shows
  which registered Studies have no published result.
- B. One consent at registration covers the future read-out, which becomes public at completion
  unless withheld.
- **Recommended default: A.** B is closer to the posture and removes the chance to hide a result,
  but asks consent for health data that do not exist yet.

**M06-Q21 · Who writes and reviews the words?**
This change adds words that carry the project's credibility: the scientific method page, the
result sentences, the consent statements, the causal-expression lists (three languages), the
plain-language sentence for each number.
- A. Drafted in English by the implementer from the spec texts, reviewed by Fabio before the
  walkthrough; Italian and Chinese fall back to English until a native reviewer has checked them.
- B. Fabio writes the method page himself.
- **Recommended default: A.** Should the consent statements also be read by a lawyer before a
  real instance opens? **Recommended default: yes, before the public BETA, not before the demo.**

**M06-Q18 · Demo data for this module.**
No demo dataset is committed (`docs/DEMO-DATA.md:8-15`). Beyond that:
- **a. Usable demo results.** `load_demo` stores results with no laboratory, no method and the
  state `entered` (`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md:197`),
  so none can enter a read-out. Options: (i) the loader sets clearly named example labels ("Example
  laboratory A (demo)", "Example laboratory B (demo)", "Example method (demo)") and the state
  `user_confirmed` in the demo user's name; (ii) leave as is: every demo read-out is
  "not determinable". **Recommended default: (i).** The second label lets one series show a
  laboratory change.
- **b. Active demo protocols.** A Study needs an active protocol; demo protocols are drafts with
  no level (Q1445, Q1446, `docs/QUESTIONS.md:675-677`). **Recommended default: take the alternative
  already offered in Q1445: name a level per persona and load the protocol as already running.**
  Which level for each persona?
- **c. A null result in the demo.** Read-outs are computed, so the outcomes are whatever the
  personas' values give. If no endpoint comes out as "no detectable change", the feature "a null
  result has the same standing" has no demo record. Options: (i) accept the failing check until
  the dataset shows one; (ii) let the persona generator sample one series of the researcher
  narrowly around a seeded centre, still inside the observed range, so that a no-change endpoint is
  likely; (iii) add endpoints on more analytes until one arises. **Recommended default: (iii),
  then (ii).** Never a typed value.
- **d. The thread of a demo Study.** No real thread exists for example data. Options: (i) a stub
  that links to a demo page saying so (`design.md` section 10); (ii) a real pinned thread on the
  forum, created by Fabio, for the demo Studies; (iii) no link. **Recommended default: (i).**
- Waits: tasks `i1`, `i2`, `i5`.

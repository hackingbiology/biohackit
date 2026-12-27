# M09 — Open decisions for Fabio (DRAFT)

Written on 2026-12-27 with the draft change in this directory. Ids are local (`M09-Q1` …); when the
change is accepted they are appended to `docs/QUESTIONS.md` with the next free numbers (the last
one there today is Q2473, `docs/QUESTIONS.md:915`) and every `M09-Q…` reference is replaced
(`tasks.md`, s1).

How to read an entry: **why** the decision is needed, the **options**, the **recommended default**
(the one the draft is written for, so work can continue), and what it **blocks**. No entry
recommends a scientific number. Where a link lifetime or an attempt limit is mentioned, it is a
product setting, named as such, and stays a setting in code.

Existing questions this change depends on and does not ask again: Q25 trend thresholds
(`docs/QUESTIONS.md:13`), Q27 link lifetime (`:17`), Q31 wrong passwords (`:25`), Q45 the missing
dashboard page (`:161`), Q79 PhenoAge LOINC codes (`:244`), Q84 organ-system groups (`:256`),
Q1395–Q1398 the empty demo dataset (`:688`–`:694`), Q1445–Q1447 demo protocols stay Drafts
(`:675`–`:679`), Q2247 analyte names (`:905`). M09-Q1, Q6, Q7, Q8, Q9, Q19 and Q23 are their
follow-ups.

---

## A. Reference data the dashboard cannot work without

### M09-Q1 · Which source defines the dashboard groups, and is it one set or two?
- **Why.** The spec names eight families (`openspec/specs/dashboards-and-doctor-view/spec.md:10`)
  and an "organ-system grid" (`:24`), but which analyte belongs to which group is nowhere stored.
  `core.OrganSystemPanel` exists with a mandatory source and no row (Q84). Without a group the
  dashboard has one bucket, "Not in a group".
- **Options.** (a) You name one published source for the groups and their expected analytes; the
  rows are entered with that citation. (b) Groups are built at run time from the panels of the
  instance's own LOINC release (nothing is committed; needs the panel import, whose file headers
  are verified, `docs/QUESTIONS.md:560`; LOINC panels are order sets, not organ systems). (c) A
  curator enters each group with its own citation through the seed path (`tasks.md`, b4), from any
  source. For all three: one set of groups used for both "family" and "organ system", or two sets.
- **Recommended default.** (c) as the mechanism, **one set** for both words, **no group seeded**.
  Please name the source of the first set.
- **Blocks.** Scenarios `group-shows-its-rationale`, `efficacy-and-safety-in-one-tile` in the demo;
  the coverage headline counts zero groups until then.

### M09-Q2 · May the demo database hold reference rows that are not real references?
- **Why.** To show range bands, a critical-value signal, a trend alert and a headline interval, the
  demo needs a range, a safety threshold, a trend rule and a clock uncertainty. None is stored, and
  a feature without demo data is not done (`docs/ROADMAP.md:51`).
- **Options.** (A) Only real rows with a cited source, also in the demo; where none exists the
  walkthrough shows the "not determinable" sentence and the demo check lists the scenario as not
  shown. (B) Demo-only rows computed from the demo corpus by a written rule, each with the source
  name "Demo corpus, not a reference", loaded only by `load_demo` and never read by a real
  instance. (C) Real rows where you can name a source now, (B) for the rest.
- **Recommended default.** **(A)**. A band computed from forum posts and drawn where a reference
  range is drawn would look like reference data, even under the demo banner. The cost is plain:
  several scenarios stay "not shown" until sources arrive (`design.md` 9.3).
- **Blocks.** Demo coverage of tasks a3, a5, a6, b2.

### M09-Q3 · What is the uncertainty of the computed clock, and may the headline appear without it?
- **Why.** The spec wants the delta "with its uncertainty interval" (`spec.md:28-31`). The research
  file holds no uncertainty figure for PhenoAge; it does record that two published constant pairs
  differ by one to two years (`docs/research/phenoage-coefficients.md`, section 1.6).
- **Options.** (a) No headline delta until an interval with a cited source is stored; the coverage
  summary is the headline and the clocks group still lists the reading. (b) Show the delta with the
  words "no uncertainty available". (c) Compute an interval from the analytical variation of the
  nine inputs, with a cited figure per analyte (a research task).
- **Recommended default.** **(a)**. Please say which published figure may be cited for the computed
  clock, or approve (c) as a research task.
- **Blocks.** Scenario `headline-then-grid` on a real instance and in the demo.

### M09-Q4 · Which clock is the headline clock, and which age is used?
- **Why.** "The headline biological-age delta uses a declared default clock" (`spec.md:39`).
  PhenoAge takes age in years; the existing endpoint takes it as a parameter (Q79).
- **Options.** Clock: (a) computed PhenoAge for everyone; (b) the newest uploaded clock when one
  exists; (c) each user chooses. Age: (a) completed years at the date of the reading, the whole-year
  age the range selector already uses (`backend/terminology/selectors.py:16`); (b) fractional years,
  which needs a stated length of the year.
- **Recommended default.** Clock **(a)**, no per-user choice in this change. Age **(a)**.
- **Blocks.** Task b2.

### M09-Q5 · May a measured value be shown when the laboratory reported no uncertainty?
- **Why.** "A number without its confidence is not shown"
  (`openspec/specs/scientific-method-and-evidence/spec.md:48-51`). Laboratories rarely print an
  uncertainty; read literally, the rule would blank every lab value.
- **Options.** (a) A measured value is shown with its provenance and the words "uncertainty not
  reported"; a number the platform derives (delta, percentile, cohort difference, slope, literature
  effect) is shown only with an uncertainty, else "not determinable". (b) The strict reading for
  both.
- **Recommended default.** **(a)**.
- **Blocks.** Nothing; it fixes the wording of every tile.

### M09-Q6 · Where do trend rules come from, and in which form? (follow-up of Q25)
- **Why.** Q25's default was "declared in code with their rationale". A slope threshold, a fit
  threshold, a minimum number of points and a jump criterion are statistical numbers, and no
  repository file states one. The draft stores them as rows with a cited source and seeds none;
  the only fixed floor is the spec's own: never from two measurements
  (`openspec/specs/statistical-methodology/spec.md:54`).
- **Options.** (a) The trend code of get-based, read at a pinned commit and entered as the first
  rule with that citation (`docs/getbased-reuse-analysis.md:61`). (b) A reference change value per
  analyte from a published biological-variation source. (c) No rule now: no trend alert anywhere
  until a rule is entered.
- **Recommended default.** **(c)** now; the scan (s0) reads (a) and (b) and proposes rows for your
  approval. Please also confirm that thresholds are cited rows and not constants in code. The draft
  prints a slope "per 365 days" so that no length of a year has to be assumed; say if another
  period is wanted.
- **Blocks.** Scenarios `sustained-trend`, `sudden-jump` outside unit tests.

### M09-Q7 · How are the nine PhenoAge analytes bound to LOINC codes? (follow-up of Q79)
- **Why.** The map is empty because loinc.org could not be fetched on 2026-11-26
  (`backend/core/phenoage_binding.py:38-42`). Since 2026-11-30 the release is on the instance
  (`docs/QUESTIONS.md:556`), so candidate codes can be listed from the local table. Nothing from
  LOINC may be committed.
- **Options.** (a) You give the nine codes and they are written in code. (b) The binding becomes
  stored rows with a source, entered per instance; a curator picks each code from the local
  release. (c) The headline stays the coverage summary on every instance.
- **Recommended default.** **(b)**; it belongs to M02 (task TG-i there). Until then (c) is what
  happens.
- **Blocks.** Task x6; every clock scenario on real data.

## B. The doctor sheet and its link

### M09-Q8 · How long does a sharing link live? (Q27)
- **Why.** The requirement says only that a link expires. The draft makes expiry mandatory and
  reads the allowed lifetimes from settings.
- **Options.** (a) One fixed lifetime. (b) The owner picks from a short list, up to a maximum.
  (c) The owner picks any date up to a maximum.
- **Recommended default.** **(b)**. The values are yours to set; as a starting point for
  discussion, a list of 7, 30 and 90 days with 30 preselected (a product setting, not a scientific
  number, changeable per instance).
- **Blocks.** The defaults of task e3; nothing in the code path.

### M09-Q9 · What happens after wrong passwords? (Q31)
- **Options.** (a) After a set number of consecutive failures the link is locked for a set time,
  then works again. (b) It stays locked until the owner unlocks it. (c) Each failure adds a growing
  delay.
- **Recommended default.** **(a)**, plus the per-client rate limit every public route has. The two
  values are settings; as a starting point for discussion, 5 failures and a lock of 15 minutes
  (product settings, like the rates in `backend/biohackit/settings.py:252-267`).
- **Blocks.** The defaults of task e4.

### M09-Q10 · Who chooses the password, and where does the token travel?
- **Options.** Password: (a) generated by the system and shown once; (b) typed by the owner.
  Token: (a) in the fragment of the address (`/share#…`), sent to the server only in a request
  body; (b) in the path (`/share/…`).
- **Recommended default.** **(a)** and **(a)**: a typed password is often weak or reused, and a
  token in the path lands in server logs.
- **Blocks.** Tasks e3, e4, f11.

### M09-Q11 · Is a sheet a fixed snapshot, and how long is it kept?
- **Options.** Content: (a) a snapshot that never changes, one link per snapshot; (b) a live view of
  current data; (c) a snapshot with a "follow the latest" switch. Retention: (a) until the owner
  deletes it; (b) deleted automatically when its last link has expired.
- **Recommended default.** Content **(a)**: the owner sees exactly what the doctor will see, and a
  value withdrawn later is marked when the sheet is opened. Retention **(a)**.
- **Blocks.** Tasks e1, e2.

### M09-Q12 · Is "Save as PDF" from the print layout enough for now?
- **Why.** The spec says "link + PDF" (`spec.md:49-52`). No PDF library is installed, and none may
  be added without a scan and your approval (as for Q74 and Q140).
- **Options.** (a) Print layout and the browser's print dialog now; a PDF file from the server
  later, after the scan. (b) Wait for an approved library before the sheet ships.
- **Recommended default.** **(a)**; task x1 stays blocked until you choose a library.
- **Blocks.** Task x1.

### M09-Q13 · May a link carry items the owner withholds from the public dashboard, and is anything kept about who opened it?
- **Options.** Items: (a) yes, whatever the owner selects for that sheet; (b) only items that are
  public. Trace: (a) only the number of openings and failures and their last times; (b) also the
  address of the caller, for the owner to see.
- **Recommended default.** **(a)** and **(a)**. Sharing with one's physician what one does not
  publish is what the password is for; the address of a physician is personal data the platform
  does not need.
- **Blocks.** The reading of scenario `link-shows-only-selected-items`.

### M09-Q16 · Is a sharing link for the whole profile needed in the first build?
- **Why.** The s01 text says "profile or doctor sheet"; its source describes the profile link as
  "la nostra vista per il medico" (`docs/getbased-reuse-analysis.md:83`).
- **Options.** (a) Doctor sheet first; the profile link later on the same model. (b) Both now.
- **Recommended default.** **(a)**. Task x2.

### M09-Q20 · What identifies the person on the sheet?
- **Options.** Name: (a) an optional free text typed for that sheet and stored only there; (b) the
  username only. Age and sex: (a) an item the owner can select, preselected; (b) never printed.
- **Recommended default.** **(a)** and **(a)**. The date of birth itself is never printed.

### M09-Q22 · Should the sheet also exist as a FHIR document?
- **Options.** (a) Not in this change; scan topic (f) evaluates a document form. (b) Now, reusing
  the M02 Observation export.
- **Recommended default.** **(a)**: no repository file maps a handover document, and none is guessed.

## C. What is public

### M09-Q14 · Does the public dashboard need an explicit choice by the owner?
- **Why.** Health data need explicit, granular, revocable consent
  (`docs/hackingbiology-project-spec.md:264`). No consent record exists; the model defaults are
  `is_public=True` (`backend/accounts/models.py:36`, `:75`).
- **Options.** (a) Nothing is public until the owner stores the choice "public", logged with its
  time; the page proposes "public". (b) Public as soon as the flags are true. (c) Publishing a
  protocol counts as consent for the results of its markers.
- **Recommended default.** **(a)**. It keeps "public by default" as the proposed answer and still
  records the consent. When the onboarding consent of `accounts-and-profiles` is built it writes
  the same choice.
- **Blocks.** Tasks d1, d2.

### M09-Q15 · Which results are public, and should the date of birth stay public elsewhere?
- **Options.** Results: (a) only `user_confirmed` and `source_verified`, the rule for public
  statistics (`docs/QUESTIONS.md:235`); (b) also `entered`, labelled as not confirmed.
  Date of birth: the existing public profile read returns date of birth, ethnicity and height
  (`backend/accounts/serializers.py:21-30`); (a) leave it; (b) return age in completed years and
  sex only; (c) return none of the three.
- **Recommended default.** Results **(a)**. For the profile read **(b)**; it is outside this
  capability and is raised here because it was found while designing the public payload, which
  never holds the date of birth.

## D. Pages

### M09-Q17 · Where does the dashboard sit in the navigation, and where does sign-in land?
- **Why.** The bottom bar has four links and fits 320 px with four
  (`frontend/src/components/BottomNav.tsx:16-23`); sign-in lands on `/today`
  (`frontend/src/lib/safe-next.ts:12`); the wireframes put the dashboard at the first level
  (`openspec/wireframes/navigation.md:13`).
- **Options.** (a) Link from `/more` and `/today`; bar and landing page unchanged. (b) The bar
  becomes Today, Dashboard, More; Nutrition and Exercise move under More. (c) Five links, if the
  mobile gate passes at 320 px. Landing: `/today` or `/dashboard`. Address of the public dashboard:
  (i) `/u?name=<username>`, which is unambiguous in the static export; (ii) `/u/<username>`, which
  needs new username rules, because a name may hold dots (`backend/accounts/usernames.py:12`) and
  a name ending in `.txt` collides with the payload file of the page
  (`backend/biohackit/frontend_views.py:35-41`).
- **Recommended default.** **(a)**, because the bar was set to its four links on 2026-12-23 after a
  review (`openspec/changes/m04-pills-therapeutics-nutrition-exercise/tasks.md:30`); the product
  argument is for (b). Landing page `/today`. Address **(i)** until M12 designs the public profile
  page. Task x5.

### M09-Q18 · Hand-written charts or a chart library?
- **Options.** (a) One hand-written SVG component, no dependency. (b) A library chosen after the
  scan.
- **Recommended default.** **(a)** now; the API does not depend on the choice. Task x3.

### M09-Q19 · Languages, decimal mark and analyte names (follow-up of Q86 and Q2247)
- **Options.** Text: (a) English complete, Italian and Chinese fall back to English and are marked
  as English, as on the other pages; (b) the doctor-facing pages (sheet, `/share`) in Italian now
  and in Chinese after a native review. Numbers: (a) printed as the stored decimal text, with a
  point, in every language; (b) with the decimal mark of the language. Names: (a) the stored
  analyte name with its LOINC code, plus the localised name where the instance has imported it;
  (b) codes only, as the completeness page does today.
- **Recommended default.** **(a)**, **(a)**, **(a)**. If the first physicians to read a sheet are
  Italian, choose (b) for the text. Task x4.

### M09-Q21 · Is a composite number per organ system wanted?
- **Why.** The project spec gives "rene: +0,3 anni" as an example
  (`docs/hackingbiology-project-spec.md:204`); no method for such a number is stored or cited.
- **Options.** (a) None; a tile lists its markers. (b) Later, with a cited method.
- **Recommended default.** **(a)**.

## E. Demo data and boundaries

### M09-Q23 · Demo personas: level, age and sex, purposes, and a storyline (follow-up of Q1445)
- **Why.** A demo protocol is a Draft with no version, so it has no span to draw, no sheet content
  and no `measures`; a persona has no birth date or sex; sampled values are independent draws
  (`backend/demo/personas.py:56-62`), so no trend is guaranteed.
- **Options and recommended defaults.**
  1. *Level and state.* A level is chosen by a user, never inferred, so you choose:
     recommended `clinician-guided-protocol` = `medical` and active (Q1445 already suggests it),
     `n-of-1-researcher` = `research` and active (its acknowledgment is logged in the demo user's
     name), `self-tracker` stays a Draft (it then shows "a draft gives no span").
  2. *Birth date and sex.* (a) Only from posts that state them (x05 a3b2); (b) declared per persona
     by the generator with a seeded choice and marked as demo attributes. Recommended **(b)**, with
     the self-tracker left without a sex so that "missing sex" is shown.
  3. *Purposes of markers.* (a) Every marker of a demo protocol is `baseline`; (b) `safety` only
     for analytes that a sourced M08 rule links to one of the persona's substances, `efficacy` only
     with a source you name. Recommended **(a)** now, **(b)** when M08's rules exist.
  4. *Storyline.* May the generator order the sampled values of one series so that a marker moves
     after an intervention starts, saying so in the provenance note? Recommended **yes, for one
     series of the n-of-1 researcher**; otherwise trend and jump are shown only by unit tests.
  5. *Earlier changes.* A protocol version is dated by the moment it is stored
     (`backend/protocols/services.py:133`), so a dose change cannot be placed inside a persona's
     past timeline, and a real user who imports a regimen that already changed cannot record when
     (`openspec/wireframes/navigation.md:35`). (a) `protocols.services` gets a validated import of
     earlier changes with their dates, marked as declared by the owner; (b) the demo shows one span
     per intervention from `in_effect_since` and the dose change only on the load day. Recommended
     **(a)**, as a task of M03 or M05; until then (b) is what the demo shows.
- **Blocks.** Task g1 and most rows of `design.md` 9.3.

### M09-Q24 · Boundaries with M05, M08 and M12, to confirm
- **Options and recommended defaults.**
  1. A critical value: this module computes the stateless *signal* from the stored threshold; the
     alert with a life cycle and the escalation are M08's. Recommended: as written.
  2. The minimum cohort size, the stratification and the published reference distributions for
     percentiles are M12's to declare and to source. Recommended: as written. Please say who
     supplies the first reference distribution, or whether it joins research programme R1.
  3. The adherence figure and the word "overdue" come only from M05. Recommended: as written.
- **Blocks.** Task s3 and the wiring tasks w1 to w7.

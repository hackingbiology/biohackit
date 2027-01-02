# MVP 1 tasks (all core)

- Contract before code: a task that adds or changes a route changes its contract first. Task 0.0a does it for the codes of design 8.
- Numbers are those of #715; 0.0a, 0.0, 0.0b, 1.0, 3.0a and 3.0b are added here. Order = the order of this page. "Uses" names tasks of other changes: do them there, with their own scenarios and "Done when"; they are not copied here.
- A task marked "after c1x" has no design yet. Do not start it before that part is written.
- Outside prerequisites, done by the outside contributor and never scheduled here: M09 `a2`, `a3`, `a4`, `f4`.
- No indicator, code, range, interval or source is typed by an implementer. If the design does not say it, stop and ask on #715.

## Writing
- [x] c1a Scope, visibility, task list, design of the reference data
- [ ] c1b Design of About me, What I take, My tests
  - [x] c1b part 1: About me: date of birth, sex, height (`design-about-me.md`)
  - [ ] c1b part 2: the rest: weight, waist, blood pressure and ethnicity in About me, What I take, My tests
- [ ] c1c Design of the picture, the plan, the printed page
- [ ] c1d Design of the own AI, PDF, photos, voice
- [ ] c1e Design of the needs and the trial, with the acceptance text and the sharing switch

## Stage 0 — Reference data
Scenarios of this stage belong to `terminology-reference-data`.
- [x] 0.0a Contracts, before the code of this stage: the range and threshold codes of design 8 and `unchecked_side` in M01, M02 and M09, and in M09 design 4 and 6.1. After m05 s1, then s2 (the M05 contract, which b1 needs)
- [ ] 0.0 Structure: review columns, the two shared queries in every read, read-only admin, versions, `IndicatorText`, age, sex and `first_active_on` on a rule (with the correction of M05 design 3.5 and of the M05 spec), bounds included or not, loader, values converted again (design 3 to 5). After 0.0a. Uses m05 b1, b2. Scenarios: `a-row-without-a-quotation-is-refused`, `a-bound-that-is-not-in-the-quotation-is-refused`, `a-factor-that-is-not-in-the-quotation-is-refused`, `an-included-age-limit-excludes-nobody`, `a-value-equal-to-a-bound-follows-the-words-of-the-source`, `a-quotation-that-is-not-in-the-source-is-refused`, `a-quoted-unit-without-a-stored-factor-is-refused`, `a-resolved-row-names-who-resolved-it`, `a-changed-row-waits-for-its-review`, `a-confirmed-new-version-replaces-the-old-one`, `a-row-in-use-cannot-be-edited-by-hand`, `a-withdrawn-factor-leaves-no-converted-value`, `a-replaced-factor-converts-again`, `two-thresholds-for-one-analyte-are-refused`, `a-threshold-for-one-group-is-refused`, `two-equally-specific-ranges-are-refused`, `loading-twice-changes-nothing`
  - [x] 0.0 part 1: `ReviewedModel` under conversions, ranges and thresholds, one active row for an identity, `in_use()` and `awaiting_resolution()` in every read with a guard test, read-only admin, quotation and review of `unit_conversion` in the loader. No route changes. Scenarios: `a-row-without-a-quotation-is-refused`, `a-factor-that-is-not-in-the-quotation-is-refused`, `a-resolved-row-names-who-resolved-it`, `a-row-in-use-cannot-be-edited-by-hand`
  - [ ] 0.0 part 2: `IndicatorText`, flags of bounds and age limits, versions with `replaces` and `first_active_on`, values converted again, loader for the other models, corrections of M05. After 0.0a. The other scenarios of 0.0
- [ ] 0.0b The range and threshold codes of design 8 in the code: `backend/core/result_ranges.py`, the M01 route, `backend/dashboards/states.py`, and the variant of M09 a3 if it is merged. Tests that expect `inside` for a threshold with one bound change here
  - [x] 0.0b part 1: the codes and `unchecked_side` in the M02 answer, the M01 route, the closed list of M09 and the result page, with the age and sex of the profile (Q3872). Needs no new column. After 0.0a. Scenarios: `a-contested-range-is-not-used`, `a-threshold-with-a-low-and-a-high-bound`, `a-value-beyond-the-missing-side-is-not-called-inside`, `a-value-without-a-range-is-still-shown`, `critical-values-that-are-not-checked-are-named`, `a-range-for-other-people-is-not-borrowed`
  - [ ] 0.0b part 2: bounds included or not in the status, after 0.0 part 2 (its scenario `a-value-equal-to-a-bound-follows-the-words-of-the-source` is listed there), and the variant of M09 a3
- [x] 0.1 The two lists as a data file, each name with its catalog entry or its analytes, and a report of what has none (design 2, 7). Scenario: `a-substance-without-a-rule-is-in-the-report`
- [ ] 0.2 Units, LOINC codes checked against release 2.83, conversions with a source (design 4). Uses m01 TG5. Scenario: `an-indicator-without-a-verified-code-is-not-loaded`
  - [x] 0.2 part 1: the first 15 analytes examined in release 2.83: 4 loaded with code and unit, 11 left out with their reason; staging runs `seed_reference`; the explicit tie replaces the name rule of Q3552. Covers the scenario
  - [x] 0.2 part 2a: 23 more analytes, measured in serum or plasma, examined in release 2.83: 11 loaded with code and unit, 12 left out with their reason. Covers the scenario
  - [ ] 0.2 part 2b: the 6 analytes that are calculated, in urine or measured on the body (HOMA-IR, eGFR, urine albumin/creatinine, weight, waist, resting pulse), those left out in parts 1 and 2a once their questions are answered (Q3847, Q3850, Q3922-Q3924), and the conversions with a source
- [ ] 0.3 Name, "what it is" and "why it matters" in English, Italian and Chinese (design 3), and the code `no_text`, in the M01 contract first
- [ ] 0.4 Reference ranges by sex and age, safety thresholds where a source states one (design 4, 5)
- [ ] 0.5 Monitoring rules and preparation for the 51 substances, in batches (design 5, 6). Uses the method of m05 r1
- [ ] 0.6 Loading on staging at each start, with the report of design 7. After e01 t8

## Stage 1 — Entering
- [x] 1.0 The visibility rule on every route that returns a person's data, before any new page. Until 3.0b nobody can share. Scenarios of `accounts-and-profiles`: `trial-data-are-not-shown-to-others`, `nothing-is-public-during-the-trial`, `the-end-of-the-trial-publishes-nothing`
- [ ] 1.1 Catalog links on staging. Uses e01 t8 (t4a, t4b, t4c are done)
- [ ] 1.2 About me, with weight, waist and blood pressure. After c1b
  - [x] 1.2 part 1: route `/api/me/about` and page `/about-me` with date of birth, sex and height, used by the plan and the ranges; invented data of the demo personas. Scenarios of `accounts-and-profiles`: `a-person-gives-birth-date-sex-and-height`, `a-field-left-empty-stays-unknown`, `a-value-that-cannot-be-stored-is-refused-beside-its-field`, `the-plan-and-the-ranges-use-the-saved-profile`, `only-the-owner-reads-and-changes-about-me`. AI entry: not affected
  - [ ] 1.2 part 2: weight, waist and blood pressure (after 0.2 part 2b), ethnicity (after a closed list with a source), the link from the gap of the planner. After c1b part 2
- [ ] 1.3 What I take (`design-taking.md`). Uses m05 a1, a2
  - [x] 1.3 part 1: the page `/taking`, read only: in use, paused, first day, total a day from the labels and what it leaves out. Scenarios of `protocols`: `everything-in-use-is-on-one-page`, `a-paused-item-is-listed-apart-and-not-counted`, `the-total-a-day-adds-only-equal-units`, `what-the-total-leaves-out-is-named`. AI entry: not affected
  - [ ] 1.3 part 2: add, change and stop something from the page, and link a product to it. Its design and scenarios come first
- [ ] 1.4 My tests: quick table, and the range printed on the report. With the code `indicator_not_loaded`. After c1b. Builds on m02 TG-b, TG-c, TG-o

## Stage 2 — Understanding
- [ ] 2.1 My picture. After c1c and M09 a2, a3, a4, f4
- [ ] 2.2 Plan engine, without calendar, grouped draws and appointments. Combines rules by design 6 and gives the plan codes of design 8. After c1c. Uses m05 b3, b4, b5. Scenarios of `measurement-planning`: `the-rule-for-the-person-s-age-gives-the-interval`, `a-rule-without-an-interval-hides-no-interval`, `an-interval-for-another-phase-hides-no-interval`, `age-not-known`, `a-new-version-of-a-rule-keeps-an-overdue-test-overdue`
- [ ] 2.3 Plan page, with reasons and sources. After c1c. Uses m05 b10
- [ ] 2.4 Biological age, only with all nine values. After c1c. Uses m02 TG-i
- [ ] 2.5 Page to print for the doctor. After c1c

## Stage 3 — Own AI (#715, section D; after 2.3)
- [ ] 4.1 MCP entry point with the reading tools. After c1d
- [x] 4.2a Drafts, part 1 (c1 part 1 of `docs/review/ai-chat-design.md`): contract, table, strict parser, matching, warnings, correction, discard, expiry (`design-drafts.md`). Scenarios of `agent-access`: `a-draft-is-kept-apart-from-the-record`, `an-unreadable-value-stays-empty`, `a-missing-unit-is-named-not-guessed`, `the-same-draft-sent-twice-is-one-draft`, `an-expired-draft-cannot-be-used`, `a-draft-of-another-person-is-not-found`, `text-in-a-draft-is-never-an-instruction`, `a-person-has-a-limited-number-of-drafts`. AI entry: the format in `skills/biohackit/SKILL.md` is unchanged; a test parses its example
- [x] 4.2b1 Drafts, part 2a: lab results confirmed into the record, all or some, duplicates of what is already there, undo within 24 hours (`design-drafts.md` section 7). Scenarios of `agent-access`: `confirmed-results-enter-the-record`, `only-the-chosen-lines-are-confirmed`, `a-line-that-cannot-be-stored-is-named-and-nothing-is-stored`, `a-result-already-in-the-record-is-asked-about`, `a-confirmation-is-undone-within-24-hours`, `a-draft-is-confirmed-only-by-its-person`. AI entry: not affected
- [ ] 4.2b2 Drafts, part 2b: the same for products, intakes and profile. After c1b. Its scenarios and design come first
- [ ] 4.2 Proposing tools and the page that confirms the drafts. After c1d, 4.2b1 and 4.2b2. The demo draft of a persona (Q3413) came with 4.2c2a
- [ ] 4.3 Permission and its withdrawal, reading and proposing apart. After c1d. Scenario: `an-agent-sees-no-more-than-its-person`
- [x] 4.2c1 Paste page and check page, part 1 (`design-drafts.md` section 8): paste, check, confirm lab results, undo, discard. Its four scenarios are the last ones of `agent-access`. AI entry: `/start` links to `/drafts`; `SKILL.md` unchanged (Q3423)
- [x] 4.2c2a Part 2a (`design-drafts.md` sections 8.1 and 8.2): correct a lab result or its report, choose the marker of a result; a demo persona has a draft to try (`data/demo/drafts.json`). Scenarios of `agent-access`: `a-person-corrects-a-line-on-the-page`, `a-person-chooses-the-marker-of-a-result`, `a-chosen-marker-teaches-the-catalog-nothing`, `a-refused-correction-keeps-what-was-typed`. AI entry: not affected (`SKILL.md` and `/start` do not say how a line is corrected on the site)
- [ ] 4.2c2b Part 2b: show the text first sent, `missing` and the report of a duplicate. Public schema: c16
- [ ] 4.4 Skill file, tried with several AIs. After c1d
- [ ] 4.5 Needs linked to the roadmap. After c1e
- [ ] 4.6 Trial with Claude, ChatGPT and a developer client; guide to connect. After c1d

## Stage 4 — PDF (section E)
- [ ] 5.1 Reading of a PDF that holds text, confirmed line by line. After c1d. Uses m02 TG-d, TG-e, TG-g
- [ ] 5.2 Format not recognised: the person's own AI first, else the site's, with consent each time. After c1d
- [ ] 5.3 Monthly limit for the site's AI; off until the limit is recorded. After c1d

## Stage 5 — Photos of products (section G)
- [ ] 6.1 Testosterone as a substance linked to its catalog entry; the other "procedure" entries that people take. After c1b
- [ ] 6.2 Search in NIH DSLD by name and barcode, with source and date. After c1d
- [ ] 6.3 Product draft and the page that confirms it. After c1d
- [ ] 6.4 Shared product card without the person, and daily total for each substance. After c1d
- [ ] 6.5 Ready cards for about 20 multivitamins, from a list to approve. After c1d
- [ ] 6.6 Skill file for photos; trial with 10 real packages, errors counted. After c1d

## Stage 6 — Telling instead of typing (section H)
- [ ] 7.1 One draft with several products, one page to confirm. After c1d
- [ ] 7.2 From a spoken or written account to a draft of what is taken. After c1d
- [ ] 7.3 From an account to a weekly exercise programme. After c1d
- [ ] 7.4 Trial with 3 people and at least 10 packages each, compared with entry by hand. After c1d

## Stage 7 — Opening (last)
- [ ] 3.0a Membership of the trial by an accepted invitation. After c1e. Scenario: `only-an-accepted-invitation-makes-a-member`
- [ ] 3.0b The sharing choice: stored with its time, its switch, reading by the group. After c1e and 3.0a. Scenarios: `sharing-with-the-whole-group`, `sharing-never-includes-account-data`, `sharing-stops-at-once`
- [ ] 3.1 Guided path from the first access to the plan. After c1e
- [ ] 3.2 Three invented people with the whole path. After c1e. Uses x05 b3c2
- [ ] 3.3 Acceptance, export, erasure. After c1e. Uses the acceptance record of s02 t3, and from s01 "Full personal data export" and "Personal data erasure"
- [ ] 3.4 The https address (operator)
- [ ] 3.5 Trial with 5 to 10 invited people. After the legal opinion and Q2849

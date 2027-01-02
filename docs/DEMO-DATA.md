# Demo dataset (`data/demo/personas.json`)

The demo dataset is one file, `data/demo/personas.json`, with a draft to try beside it
(`data/demo/drafts.json`, see "The draft to try"). **It is invented.** Fabio decided
on 2026-12-28 (#670) that the personal records of the three demo personas are made up,
realistic and clearly marked as synthetic. No value in it was measured on anyone. Spec:
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`,
requirement "Committed demo dataset".

## What the file holds

| Persona (Q841) | Lab dates in 2026 | Lab values |
| --- | --- | --- |
| `self-tracker` | 5, from 12 January to 14 December | lipids, blood sugar, HbA1c, hs-CRP, vitamin D3 |
| `clinician-guided-protocol` | 6, from 8 January to 3 December | lipids, ApoB, blood sugar, HbA1c, creatinine, ALT |
| `n-of-1-researcher` | 6, from 5 January to 14 December | ferritin, haemoglobin, TSH, vitamin D3, hs-CRP, blood sugar |

Each persona also has products, one active protocol and intakes, a nutrition plan and an
exercise plan; two of them have a therapy (all below).

- `"synthetic": true` at the top marks the whole file.
- `analytes` gives each LOINC code a short name in our own words. No LOINC name is copied.
- Every value has the provenance `{"kind": "synthetic", "note": "synthetic demo data,
  invented: not a measurement of any person"}` and nothing else.
- The codes and units were read in LOINC 2.83 (`Loinc.csv`) when the task was planned.
  Only these pairs may be used; `ALLOWED_UNITS` in
  `backend/tests/test_committed_demo_dataset.py` lists them.

On screen, the banner on every demo page says that the data are examples and not real
measurements. A downloaded lab report carries its own mark: the note on every FHIR
Observation, and `"synthetic": true` with the note at the top of the OMOP file.

### About me

Each persona has an `about` block: date of birth, sex and height, as the page `/about-me`
stores them. They are invented and carry the synthetic provenance, like every other value.

| Persona | Date of birth | Sex | Height |
| --- | --- | --- | --- |
| `self-tracker` | 1986-05-17 | male | 178.0 cm |
| `clinician-guided-protocol` | 1967-09-23 | male | 174.5 cm |
| `n-of-1-researcher` | 1991-02-08 | female | 166.0 cm |

### Products, protocol and intakes

| Persona | Level | Protocol since | Each intake | Intakes in the file until |
| --- | --- | --- | --- | --- |
| `self-tracker` | research | 13 January 2026 | vitamin D3 25 ug daily; fish oil 1000 mg daily | 14 December 2026 |
| `clinician-guided-protocol` | medical | 9 January 2026 | metformin hydrochloride 500 mg twice daily; lovastatin 10 mg daily | 3 December 2026 |
| `n-of-1-researcher` | research | 6 January 2026 | creatine monohydrate 3000 mg daily; vitamin D3 25 ug daily | 14 December 2026 |

`intakes` holds runs: from a first to a last day, one intervention has one state (`done`,
`partial`, `skipped`, `missed`) or `null`, an intake nobody marked. Every day from the
start of the protocol to the last lab date is in one run.

`self-tracker` also has one intervention without a schedule to tick off: "Herbal tea",
"some evenings, before bed". It is invented and holds only these words: no product, dose,
catalog entry or intakes, because no source was read for one. It shows how `/today` and
`/intakes` name what has no schedule, and `/planner` says that it is not linked to the catalog.

That a persona takes a product is invented. The name, contents and dose of a product are
not: they were read on its label. The label address is the only link the file may hold.

| Product | Label, read on 2026-12-31 | Sentence that gives the dose |
| --- | --- | --- |
| Vitamin D3 25 mcg (1000 IU), 25 mcg in one softgel | NIH label database: <https://api.ods.od.nih.gov/dsld/v9/label/304857> | "Adults: Take one (1) softgel daily as a dietary supplement or as directed by your healthcare professional." |
| Fish Oil 1000 mg, with 300 mg of omega-3 fatty acids in one softgel | NIH label database: <https://api.ods.od.nih.gov/dsld/v9/label/239401> | "Adults, take one softgel daily with food as a dietary supplement." |
| Creatine Monohydrate, 3000 mg in 3 tablets | NIH label database: <https://api.ods.od.nih.gov/dsld/v9/label/339433> | "Consume 3 tablets, once daily." |
| Metformin hydrochloride tablets USP, 500 mg | DailyMed: <https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=583dac53-65e7-4710-912a-ecd89d07ad03> | "The recommended starting dose of metformin hydrochloride tablets is 500 mg orally twice a day or 850 mg once a day, given with meals." |
| Lovastatin tablets USP, 10 mg | DailyMed: <https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=df7ddf4f-d569-431e-81f1-9129d7043150> | "A starting dose of 10 mg of lovastatin may be considered for patients requiring smaller reductions." |

- The creatine label gives 3000 mg for 3 tablets; the 1000 mg for one tablet in the file is
  that number divided by 3.
- `ug` is the UCUM code of the microgram (the "mcg" of the label), checked on 2026-12-31
  with the UCUM service of the NLM: 1 `ug` is 0.001 `mg`.
- The labels are of the United States. No EU or Chinese label was read (Q2876).

**Left out, because no label was read for them:** testosterone, berberine and rapamycin.
No other statin than lovastatin is in the file.

### What each persona sees on "What I take"

The page `/taking` lists the interventions above and adds up the labels: amount in one unit
of the product × units a day.

| Persona | Total a day, from the labels | Not in the total |
| --- | --- | --- |
| `self-tracker` | vitamin D3 25 ug; fish oil 1000 mg; omega-3 fatty acids 300 mg | Herbal tea: no product |
| `clinician-guided-protocol` | metformin hydrochloride 1000 mg (2 × 500 mg); lovastatin 10 mg | none |
| `n-of-1-researcher` | creatine monohydrate 3000 mg (3 × 1000 mg); vitamin D3 25 ug | none |

Fish oil and omega-3 stay two lines, because the label counts them apart (Q4198). No persona
has a paused protocol. `backend/tests/test_taking.py` compares the totals with the file.

### Catalog entries

An intervention may hold `catalog_entry`: the slug of its review in the evidence catalog
(Evipedia). `load_demo` then links the intervention to the substance of that entry. Each
review below was opened on the day shown, with its name file (the same address followed by
`.meta.json`), which gives its main name and its other names.

| Name in the file | Slug | Address | Opened | Why |
| --- | --- | --- | --- | --- |
| Vitamin D3 | `vitamin_d` | <https://evipedia.ai/vitamin_d> | 2026-12-31 | The entry "Vitamin D" gives "Vitamin D3" as another name. It also covers vitamin D2 (Q3497). |
| Metformin hydrochloride | `metformin` | <https://evipedia.ai/metformin> | 2026-12-31 | The entry "Metformin" gives "Metformin Hydrochloride" as another name: a salt (Q3497). |
| Creatine monohydrate | `creatine` | <https://evipedia.ai/creatine> | 2026-12-31 | The entry "Creatine" gives "Creatine Monohydrate" as another name, and its protocol table names this form (Q3497). |
| Lovastatin | none | <https://evipedia.ai/statins> | 2026-12-31 | No entry of its own: <https://evipedia.ai/lovastatin> answers 404 and the search of the site gives only entries on statins. "Statins" lists it among the drugs of a class, so it is not the same substance (Q3498). |
| Fish oil | none | <https://evipedia.ai/omega_3> | 2026-12-31 | No entry of its own: <https://evipedia.ai/fish_oil> answers 404. "Omega-3" gives "Fish Oil" as another name, but the label counts the two apart: 1000 mg of fish oil hold 300 mg of omega-3. A link would read 1000 mg as omega-3 (Q3498). |
| Omega-3 fatty acids | none | <https://evipedia.ai/omega_3> | 2026-12-31 | Only an ingredient of the fish oil: no intervention has this name, and an ingredient holds no `catalog_entry`. |

The ingredients of a product keep the substance named on the label, also when the
intervention is linked to an entry with a broader name.

### How the clinician-guided protocol fits the lab values

The lab values of b3c1 did not change. From the first to the last date total cholesterol
goes from 246 to 208 mg/dL (-15%), LDL from 166 to 134 (-19%), HDL from 42 to 46 (+10%).
The lovastatin label (Table II, 10 mg in the evening, after 6 weeks) gives mean changes of
-16%, -21% and +5%. Fasting blood sugar goes from 108 to 98 mg/dL and HbA1c from 6.0 to
5.7%, the direction expected with metformin; creatinine stays between 0.95 and 0.98 mg/dL
and ALT goes down from 38 to 28 U/L.

Two limits: the invented values fall slowly over 11 months, while the label reports its
changes after 6 weeks; and the metformin label is for type 2 diabetes, a diagnosis the file
does not state. The file shows how the site works. It is not an example of a treatment.

Ferritin and haemoglobin of `n-of-1-researcher` go up with no product in the file that
explains it: iron is not among the substances of the task.

### Nutrition, exercise and therapy sessions

The three tables below give the whole routine of each persona. In the file, `nutrition`
holds a `plan` and runs of `days`; `exercise` holds a `profile` and runs of `sessions`, each
for one `kind`; `therapy_sessions` holds a name, a rhythm (`cadence`), a first day and
`runs`. A run is a first day, a last day and one state; `null` means that nobody marked it.
A state counts only on the days when a session is due.

`self-tracker`, until 14 December 2026:

| What | Plan | Since | Days that are not `followed` or `done` |
| --- | --- | --- | --- |
| Nutrition | intermittent fasting, 12:00 to 20:00 | 13 January | deviated 21-22 February, 9-11 May, 4 October; unmarked 20-26 July |
| Strength | Tuesday and Friday | 13 January | skipped 21-27 March; unmarked 20-26 July; partial 16-20 November |
| Cardio | Monday, Wednesday and Saturday | 13 January | skipped 9-11 May; unmarked 20-26 July; missed 5-10 October |
| Therapy: Sauna | Sunday | 1 February | skipped 9-11 May; unmarked 20-26 July |

`clinician-guided-protocol`, until 3 December 2026 (no therapy):

| What | Plan | Since | Days that are not `followed` or `done` |
| --- | --- | --- | --- |
| Nutrition | conventional | 9 January | deviated 28-29 March, 15-16 June; unmarked 3-5 August |
| Cardio | every 2 days | 9 January | skipped 28-29 March; missed 15-17 June; unmarked 3-5 August |
| Mobility | every day | 9 January | missed 14 February; unmarked 3-5 August; skipped 11 October |

`n-of-1-researcher`, until 14 December 2026:

| What | Plan | Since | Days that are not `followed` or `done` |
| --- | --- | --- | --- |
| Nutrition | conventional; 40% carbohydrate, 30% protein, 30% fat | 6 January | deviated 6 April, 1-9 August; unmarked 16-17 November |
| Strength | Monday, Wednesday and Friday | 6 January | missed 21-22 June; skipped 1-9 August; partial 19-25 October; unmarked 16-17 November |
| Cardio | Saturday | 6 January | skipped 1-9 August; unmarked 16-22 November |
| HIIT | yes; M04 stores no plan and no session for it | | |
| Therapy: Cold plunge | every 7 days | 10 March | skipped 1-9 August; missed 19-25 October; unmarked 16-17 November |

The eating hours and the three shares are what an invented person says about themselves.
They come from no source and are not a recommendation.

**Left out, and why:**

- Temperature, duration, intensity and every other setting of a therapy: no source was read
  for one (Q3272). The name may hold only letters and spaces, so that no setting enters it.
- Foods, calories, sets, repetitions and exercise loads: M04 does not store them.
- Notes on a deviated day: free text could carry a name, a link or a food.
- Any claim that a habit changed a lab value, and any detail from a forum post.

### Declared tests

`measures` in the protocol of a persona holds the tests that this person chose to repeat.
`load_demo` stores them with the protocol, and the page `/planner` makes the plan from them.

**The rhythm is invented and is not a recommendation.** Each number of days is a distance
between two lab dates of the same persona, not the interval of a guideline. The purpose is
invented too: it is why this person says they do the test.

`self-tracker`:

| Test | LOINC | Purpose | Repeated every (days) |
| --- | --- | --- | --- |
| Vitamin D3 (25-OH) | 1989-3 | efficacy | 91 |
| hs-CRP (sign of inflammation) | 30522-7 | efficacy, optional | 84 |
| HbA1c (long-term blood sugar) | 4548-4 | baseline | none |

`clinician-guided-protocol`:

| Test | LOINC | Purpose | Repeated every (days) |
| --- | --- | --- | --- |
| LDL cholesterol (calculated) | 13457-7 | efficacy | 63 |
| HbA1c (long-term blood sugar) | 4548-4 | efficacy | 63 |
| ALT (liver enzyme) | 1742-6 | safety | 63 |
| Blood creatinine | 2160-0 | safety | 77 |
| ApoB | 1884-6 | baseline | none |

`n-of-1-researcher`:

| Test | LOINC | Purpose | Repeated every (days) |
| --- | --- | --- | --- |
| Vitamin D3 (25-OH) | 1989-3 | efficacy | 70 |
| Haemoglobin (blood count) | 718-7 | safety | 70 |
| Ferritin (iron stores) | 2276-4 | safety | none |
| TSH (thyroid) | 3016-3 | baseline | none |

- A test with the purpose `baseline` is asked once, so it has no rhythm. Ferritin has none on
  purpose: the plan then says that it does not know how often to repeat it.
- No safety rule is stored, so each plan also says that it is not a safety check. The page can show
  the rules of several areas side by side, but staging shows none until the first reviewed rows are
  loaded (task r1 part 2b). Only tests use invented rules.
- **The statuses move with the calendar.** The last lab dates are 3 and 14 December 2026, and
  the plan is computed for the day it is opened. From February 2027 the tests pass their date,
  one after the other, and the page shows them as late or overdue (Q3822).
- The file marks each declared test as synthetic. The database has no provenance row for it:
  the mark of the file and the demo banner cover it (Q3823).

## The draft to try

`data/demo/drafts.json` holds one draft for `self-tracker`, as if their own AI had written it.
Enter as this persona and open "Paste from your AI" on the More page: the draft is listed
there. It is invented, and the file has the same synthetic mark and note.

| Result | Date | Value | What it shows |
| --- | --- | --- | --- |
| Glycated haemoglobin | 28 December 2026 | 5.4 % | a name we do not know: choose the marker by hand (HbA1c) |
| C-reactive protein, high sensitivity | 28 December 2026 | 0.9, no unit | the unit is missing: write it (mg/L) and choose the marker (hs-CRP) |
| Glucose, fasting | 14 December 2026 | 90 mg/dL | already in the record of this persona: after you choose the marker (fasting blood sugar), the save asks first |

Markers and units are among those of the persona's own reports. The draft holds no range
printed on a report. No accepted name of a marker is loaded, so each result needs its marker.

To change it, keep one block for each persona and use the format of
`skills/biohackit/SKILL.md`. Run `python3 tools/demo/check_dataset.py` and
`backend/tests/test_demo_drafts.py`, whose cases are those of the table.

## How to edit it

1. Edit `data/demo/personas.json` by hand. Write values as text (`"5.6"`, not `5.6`).
2. Keep one timeline for each persona: 4 to 6 lab dates over about 12 months, with gradual
   changes. On a date with all four lipids, LDL (13457-7) is total cholesterol minus HDL
   minus triglycerides divided by 5.
3. For a new code, read the LOINC code and the UCUM unit in the source first. Then add the
   pair to `ALLOWED_UNITS` and a name to `analytes`. Use one unit for each code.
4. Never add a pseudonym, post, link, citation, reference range, threshold or a dose
   without a fetched label.
5. For a product, open its label first. Write its address, the day and the dose sentence in
   the file and in the table above. Only the sites in `LABEL_HOSTS`
   (`tools/demo/check_dataset.py`) are accepted.
6. For nutrition, exercise or a therapy, change the runs so that each begins on the day after
   the one before it. The first run of an activity or a therapy begins on its `start_date`.
   Give a state only to a run with a day when a session is due. Change the tables above too.
7. For a `catalog_entry`, open the review first. Write the slug only when the review gives
   the name of the file and is about that one substance. Add the row to "Catalog entries",
   also for a name without an entry.
8. For a declared test (`measures`), use a code that the persona already has in `labs`, and as
   `interval_days` a distance between two of its own lab dates, never a number from a
   guideline. Leave the key out when there is no rhythm. Change the table in "Declared tests".
9. An intervention without a schedule to tick off holds only `name`, `schedule` and
   `provenance`. Write both texts in plain words: letters, spaces and commas, no digit. The
   check refuses a run of intakes on it.
10. In `about` write a date of birth before the first lab date, one of the values of
    `accounts.models.Sex` and a height as text, with at most one decimal. No other key is
    accepted. Change the table in "About me".
11. Run `python3 tools/demo/check_dataset.py` and the tests
    `backend/tests/test_about_me.py`,
    `backend/tests/test_committed_demo_dataset.py`,
    `backend/tests/test_demo_catalog_links.py`,
    `backend/tests/test_demo_declared_tests.py`,
    `backend/tests/test_synthetic_demo_data.py` and
    `backend/tests/test_synthetic_demo_habits.py`.

## How it is loaded

From `backend/`, with `BIOHACKIT_DEMO_PASSWORD` set, on a migrated database:

```
python manage.py load_demo --personas ../data/demo/personas.json
```

The command refuses a database that holds a user who is not a demo user. For a file marked
synthetic it creates the `Unit` and `Biomarker` rows that are missing, under the source
"Synthetic demo data" (Q2645). It adds no ranges, categories, conversions or LOINC terms,
and it never changes a row that exists: after renaming an analyte, start from a new demo
database. A second run on the same day replaces the lab reports, protocols, products,
intakes, nutrition, exercise and therapy records and leaves the same counts.

For the products it also creates the missing `Substance` rows, with the name only (Q2874).
A name in the file means the substance whose own name it is. A synonym does not count, and of
several substances with the name the oldest is used (Q3499). So the command gives the same
records before and after `link_substances`, and also when a name of the catalog is accepted
later.

An intervention with a `catalog_entry` gets the substance of that entry. The catalog must be
imported and linked first (`docs/STAGING.md`). If the entry is absent, withdrawn or not linked,
the intervention is loaded without the link and the command prints how many are missing, for
example `0 interventions linked to their catalog entry, 4 links missing`. The next load after
the linking adds them.

The protocol starts as already running. Marks are dated at noon (UTC) of the due day, and
the protocol is tracked since its start; its version 1 keeps the load date, because a
version cannot be changed. Each intervention carries its typed schedule, counted from that
start, so the site works out the due intakes of every day: the Today page does not empty
some days after a load, and the days between the last date in the file and the load day are
shown as due and unmarked. Only the intakes to which the file gives a state are stored: a
`null` run, the load day and the days after it have no row (Q3779, closed). The intakes in
the file must end before the load day.

Nutrition, exercise and therapy records go through the same services as the site
(`backend/demo/habits.py`). Marks are dated at noon (UTC) of their day. Therapy sessions of
the load day and of the next 14 days are created without a mark. Exercise sessions are not
created: the site works out the due ones from the plan, so those between the last date of the
file and the load day are shown as unmarked.

These services accept a day at most 366 days back. The file starts in January 2026, so from
January 2027 its first days are too old. The command leaves them out, keeps the later ones
and prints the counts, for example `left out 3 nutrition days (more than 366 days before the
load day)`; it does not fail (Q3273). It counts the days that would have had a record. An old
exercise session that was left out is shown as unmarked. Lab values, products and intakes
have no such limit.

The draft comes from the file `drafts.json` beside the personas file; without it, no persona
has a draft. Each load deletes the drafts and confirmations of the personas, also those a
visitor made, and makes the draft again, open for 7 days (Q4128). After that it is shown as
expired until the next load.

A visitor can change the date of birth, sex and height of a persona on `/about-me`, where the
page asks not to write one's own data (Q4153). Each load writes the values of the file again.
A profile has no provenance row: the mark is in the file and in the banner of the site
(Q4154).

A record that the demo user changes loses its synthetic provenance row, because it is no
longer the invented one. A reload puts everything back.

AI entry: not affected (no function that a person uses through an AI changes).

## What it must never feed

Synthetic values are never a source for distributions, reference or optimal ranges,
evidence, statistics about people, or open-data exports. The distributions builder and
`build_personas` refuse a synthetic record. The dataset check refuses a file that mixes
synthetic values with values from posts. The loaded results have no laboratory and no
method, so they are never eligible for aggregation.

# The pipeline from public posts (not used for the committed file)

The pipeline below reads public forum posts. Its output stays in the git-ignored
`data/vendor/`; nobody types or edits a value, pseudonym, URL or hash in it.

## Result on 2026-12-11: no lab value found

The pipeline was run on the real snapshots on 2026-12-11 and accepted **0 lab records and
0 therapy records**. A file without a lab series is not a dataset (it fails
`tools/demo/check_dataset.py`). The questions are Q1395–Q1399 in `docs/QUESTIONS.md`;
the follow-up, x05 b3a2, is on hold since the invented dataset replaced it.

### Counts of the run (from `extract_demo --summary`)

| What | Count |
| --- | --- |
| Source directories listed in `corpus.sources` | `lifespan.io`, `rapamycin.news` |
| Sources with at least one post read | `rapamycin.news` only (see "Counts per source") |
| Listing queries | `/tag/blood-test.json`, `/tag/dosing.json`, `/tag/side-effect.json`, `/tag/supplements.json`, `/wp-json/wp/v2/posts?search=blood+test` |
| Snapshots read (latest per URL) | 117 |
| Snapshots that are not a Discourse topic (`not-a-topic`) | 11 |
| Posts read | 1121 |
| Post date window | 2022-04-01 to 2026-12-10 |
| Unusable posts, hash mismatches, unreadable snapshots | 0 (reason not present in the summary) |
| Lab lines dropped as `no-exact-match` | 2566 |
| Lab lines dropped as `non-ascii` | 1450 |
| Therapy lines dropped as `no-exact-match` | 2566 |
| Therapy lines dropped as `non-ascii` | 1450 |
| **Lab records accepted** | **0** |
| **Therapy records accepted** | **0** |
| Distributions (analytes, therapies) | 0, 0 |
| Personas with a lab series or a therapy | 0 of 3 |

#### Counts per source (from `demo_unit_gap`)

| Source | Snapshots read | Not a topic | Posts read |
| --- | --- | --- | --- |
| `lifespan.io` | 1 | 1 | **0** |
| `rapamycin.news` | 116 | 10 | 1121 |

**All 1121 posts come from rapamycin.news; lifespan.io contributed no post.** Its one
snapshot is the WordPress listing `/wp-json/wp/v2/posts?search=blood+test`. The extractor
reads posts only from Discourse topic snapshots (`/t/<id>.json`, `_posts` in
`backend/demo/extract.py`), so that snapshot is counted as `not-a-topic`. `extract_demo`
then listed `lifespan.io` under `corpus.sources`, because it listed every snapshot directory
before reading a post, and `build_personas` copied that corpus block into
`personas.json`. This was fixed in x05 a2c (Q1400): only sources with a post read are
listed.

The crawl directory holds the run logs `run-2026-12-09.log` and `run-2026-12-10.log`
(the crawl dates, from the file names).

Terminology in the database used for the run: LOINC 2.83 (`import_loinc` reported 112405
terms, 69960 consumer names, 193757 linguistic variants), 266632 distinct ASCII analyte
names, **0 UCUM `Unit` rows and 0 substance names**.

### Why nothing was accepted

1. **No units (Q1395).** A migrated database holds no `terminology.Unit` row: no unit seed
   file is committed (`backend/terminology/seed/README.md`), because the UCUM licence
   question (Q9, Q354) is open. The recognizer is given the unit list by the caller; with
   an empty list it matches no line. The same holds for therapies: the substance registry
   is empty on a migrated database (Q1397).
2. **The posts rarely hold whole-line values (Q1396).** `manage.py demo_unit_gap` counts
   what the recognizer would keep if any token without a space counted as a unit. It uses
   the recognizer's own line, table-row, longest-name and plain-number rules
   (`backend/demo/unit_gap.py`), writes nothing and prints no pseudonym, URL or value.
   The token in the unit slot is text a poster wrote, so it is printed as written only
   when it is a unit of the kind the LOINC property names; otherwise only its shape is
   printed (each run of letters as `a`, each run of digits as `9`).
   Run of 2026-12-12 on the same snapshots and database (same counts as on 2026-12-11):

   ```
   python backend/manage.py demo_unit_gap --snapshots <crawl>
   ```

   | What | Count |
   | --- | --- |
   | Lines or table cells that are `<known LOINC name> [:=]? <number> <any token>` | 7 |
   | Shapes of the 7 tokens (letters as `a`, digits as `9`) | `(a-9)` 1, `/9.9/9.9` 2, `/9/9.9` 1, `a` 1, `a/a` 2 |
   | Of the 7, the name maps to exactly one LOINC code | 1 |
   | Of that 1, the token is a unit of the kind the LOINC property names | 0 |
   | (LOINC code, unit) groups that could become a distribution | 0 |
   | Posters with two or more such values | 0 |

   So with LOINC 2.83 names and the current rules, **no unit seed can make this corpus
   give a lab record**: the last two steps (one LOINC code, unit fits the property) do not
   depend on the `Unit` table. The count says nothing about other formats in the posts;
   the 2566 `no-exact-match` lines were not classified.

### Reproducibility

Two `build_personas --seed 0` runs on the same inputs gave the same file:

```
62cebdda356030728db508f28afdc1c2457440290c7c29a2abfeb9efe9d5e74a  run1/personas.json
62cebdda356030728db508f28afdc1c2457440290c7c29a2abfeb9efe9d5e74a  run2/personas.json
```

This is the hash of the empty result (three personas without values). It fails the
dataset check with `a persona holds no value with provenance` and is not committed.

## Rebuild commands

Run from the repository root with `DATABASE_URL` unset (SQLite) and
`BIOHACKIT_DATA_DIR` set to a scratch directory under the git-ignored `data/vendor/`.
`<crawl>` is the crawl output directory (`data/vendor/crawl/`, written by `tools/crawl/`),
`<loinc>` the user-supplied LOINC release folder. Vendor data are never committed.

The 2026-12-10 crawl fetched only the first page of each topic (`/t/<id>.json`). Since
x05 a2c the crawler also fetches the later posts of each topic in chunks
(`/t/<id>/posts.json?post_ids[]=...`), so recrawl first (operator only, with network) and
then count again (Q1396 default (a)). The counts above are from the old crawl:

```
python3 tools/crawl/crawl.py --source rapamycin.news --out data/vendor/crawl/
```

`extract_demo` reads the chunk snapshots as posts of their topic (a post in two
snapshots is read once; a chunk post whose id is no longer in the `post_stream.stream`
of the newest copy of its topic is skipped as `chunk-post-not-in-topic-stream`, so a
post deleted since is not read, while an unchanged chunk stays readable after its topic
body changed) and its `corpus` block names only the sources, and their listing
queries, that gave at least one post read (Q1400), so lifespan.io is not credited while
it gives 0 posts.

```
python backend/manage.py migrate --noinput
python backend/manage.py import_loinc <loinc> --release-version 2.83
python backend/manage.py extract_demo --snapshots <crawl> \
    --out data/vendor/demo/records.json \
    --therapies-out data/vendor/demo/records.therapies.json \
    --distributions-out data/vendor/demo/records.distributions.json \
    --summary data/vendor/demo-summary.json
python backend/manage.py build_personas --seed 0 \
    --records data/vendor/demo/records.json \
    --therapies data/vendor/demo/records.therapies.json \
    --distributions data/vendor/demo/records.distributions.json \
    --out data/vendor/demo/personas.json
sha256sum data/vendor/demo/personas.json
python3 tools/demo/check_dataset.py data/vendor/demo
python backend/manage.py demo_unit_gap --snapshots <crawl>
```

The last command is read-only. It prints the counts per source and the any-unit counts
used above; run it when the extraction gives few or no records.

Run `build_personas` twice and compare the hashes. The seed is always 0. Do not copy the
result over `data/demo/personas.json`: that file is the invented dataset. The tests in
`backend/tests/test_committed_demo_dataset.py` also check a pipeline file built from
fixture records.

## Takedown

A poster asks to be removed:

1. Add the pseudonym, exactly as published, on its own line in
   `backend/demo/removals.txt` (matching ignores case).
2. Run the rebuild commands. `extract_demo` writes no record for that pseudonym and
   `build_personas` drops it again, so it reaches no record, distribution or persona.
3. `python3 tools/demo/check_dataset.py data/vendor/demo` fails if the pseudonym is still
   in the rebuilt files. Commit `removals.txt`. The committed dataset holds no poster.

The raw snapshots stay in the git-ignored `data/vendor/crawl/` (Q843).

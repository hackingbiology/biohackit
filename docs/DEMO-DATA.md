# Demo dataset (`data/demo/personas.json`)

The demo dataset is one file, `data/demo/personas.json`. **It is invented.** Fabio decided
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

Protocols, products, intakes, nutrition and exercise follow in task b3c2.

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

## How to edit it

1. Edit `data/demo/personas.json` by hand. Write values as text (`"5.6"`, not `5.6`).
2. Keep one timeline for each persona: 4 to 6 lab dates over about 12 months, with gradual
   changes. On a date with all four lipids, LDL (13457-7) is total cholesterol minus HDL
   minus triglycerides divided by 5.
3. For a new code, read the LOINC code and the UCUM unit in the source first. Then add the
   pair to `ALLOWED_UNITS` and a name to `analytes`. Use one unit for each code.
4. Never add a pseudonym, post, link, citation, reference range, threshold or a dose
   without a fetched label.
5. Run `python3 tools/demo/check_dataset.py` and the tests
   `backend/tests/test_committed_demo_dataset.py` and
   `backend/tests/test_synthetic_demo_data.py`.

## How it is loaded

From `backend/`, with `BIOHACKIT_DEMO_PASSWORD` set, on a migrated database:

```
python manage.py load_demo --personas ../data/demo/personas.json
```

The command refuses a database that holds a user who is not a demo user. For a file marked
synthetic it creates the `Unit` and `Biomarker` rows that are missing, under the source
"Synthetic demo data" (Q2645). It adds no ranges, categories, conversions or LOINC terms,
and it never changes a row that exists: after renaming an analyte, start from a new demo
database. A second run replaces the lab reports and leaves the same counts.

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

# Reference data of the first release: what is there and what is missing

For [#715](https://github.com/hackingbiology/biohackit/issues/715), task 0.1 of
`openspec/changes/mvp1-first-release/`. The lists are in
`backend/terminology/data/mvp1_set.json`: 40 indicators and 51 substances. Being on a list is
not advice.

This page will also hold the proposed rows, those not found and those contested (design 5). There
are none yet: no code, unit, range, threshold or rule has been proposed.

## The catalog that was read

- Source: Evipedia, <https://evipedia.ai/>, read with `manage.py import_evipedia` on 2026-12-31 at
  20:50 UTC, into a temporary SQLite database outside the repository. The texts are not committed.
- 949 entries, all live. Content hash of the release:
  `e231574b21a72e2abd5d7d8f97c30e263244f26cf950b56a594e29baf40ebf86`.
- Then `manage.py link_substances --offline` gave a substance to 798 entries.
- LOINC was not imported in that database, and no biomarker was stored. So every analyte is
  without a verified code.

## Result

| | Number |
|---|---|
| Indicators | 40 |
| Indicators without analytes | 2 |
| Analytes named by the design | 44 |
| Analytes without a verified code | 44 |
| Substances | 51 |
| Substances with a live entry | 50 |
| … of which linked to a substance | 49 |
| … of which of another kind, not linkable | 1 |
| Substances without an entry | 1 |
| Substances without a rule | 51 |

### Names that need a decision

| Name | What was found | Question |
|---|---|---|
| collagen | No slug. No entry has the name "Collagen". `collagen_hydrolysate`, `undenatured_type_ii_collagen` and `gelatin` are different products | Q3549 |
| testosterone | `male_hrt`, which gives "Testosterone" among its names. It is a procedure, so it cannot be linked until task 6.1 | Q2855 |
| statins, PCSK9 inhibitors, estrogens | `statins`, `pcsk9_inhibitors`, `estrogen`: entries of a group. No member is inferred | Q2854, Q3551 |
| finasteride | Two entries have this main name. `finasteride` was taken, not `finasteride_hair` | Q3550 |
| blood count | The design names no analyte | Q3547 |
| blood pressure | The design names no analyte | Q3548 |

The other slugs are the entry with that main name, or with that name among its other names (for
example NR is `nicotinamide_riboside`, psyllium is `psyllium_seed_husks`).

## The report as printed

Command: `backend/.venv/bin/python backend/manage.py seed_reference`, on that database, on
2026-12-31. A second run printed the same lines. The first three lines, about the seed files, are
left out: no seed file is committed.

```text
first set: 40 indicators, 51 substances
first slice: 8 (testosterone; rapamycin; metformin; statins; creatine; omega-3; vitamin D; berberine)
indicators without analytes: 2 (blood count: Design section 2 names no analyte for the blood count (Q3547); blood pressure: Design section 2 names no analyte for the blood pressure (Q3548))
analytes without a verified code: 44 (HbA1c; glucose; insulin; HOMA-IR; LDL; HDL; triglycerides; ApoB; Lp(a); ALT; AST; GGT; bilirubin; alkaline phosphatase; albumin; creatinine; eGFR; cystatin C; urea; urine albumin/creatinine; uric acid; ferritin; iron; high-sensitivity CRP; homocysteine; B12; folate; vitamin D; sodium; potassium; calcium; magnesium; zinc; TSH; T4; T3; testosterone; estradiol; IGF-1; PSA; CK; weight; waist; resting pulse)
substances without a catalog entry: 1 (collagen: No entry is named collagen, and collagen_hydrolysate, undenatured_type_ii_collagen and gelatin are different products (Q3549))
substances whose entry is not live in this catalog: 0
substances whose entry is of another kind and cannot be linked: 1 (testosterone: male_hrt is procedure)
substances whose entry is not linked: 0
substances without a rule: 51 (testosterone; rapamycin; metformin; acarbose; statins; ezetimibe; PCSK9 inhibitors; empagliflozin; semaglutide; tirzepatide; tadalafil; telmisartan; low-dose aspirin; low-dose naltrexone; finasteride; levothyroxine; estrogens; DHEA; BPC-157; TB-500; thymosin alpha-1; GHK-Cu; CJC-1295; ipamorelin; tesamorelin; epitalon; MOTS-c; retatrutide; creatine; omega-3; vitamin D; vitamin K2; magnesium; zinc; iron; B12; folate; NMN; NR; CoQ10; taurine; glycine; NAC; berberine; curcumin; melatonin; ashwagandha; collagen; spermidine; urolithin A; psyllium)
```

What staging prints is unknown: the command does not run there yet (task 0.6).

## What the report does not say yet

- **Rules**: no table holds them before task b1 of M05, so every substance is without a rule.
- **Ranges, thresholds, texts, contested rows** (design 7): they come with tasks 0.0 part 2 to 0.5.

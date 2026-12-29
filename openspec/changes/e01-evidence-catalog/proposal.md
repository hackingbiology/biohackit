# E01 — Evidence catalog

Approved by Fabio on 2026-12-29: the first list is the one of Evipedia, with a structure that is orderly, scales, and can be browsed like Evipedia itself. Ticket: #703. It comes before the code of M05.

## Why
The substance catalog is empty: no protocol item can be linked and no safety test can be looked up. Evipedia (Forever Healthy) publishes its whole library in one file, for reuse, under **CC BY 4.0**.

## What was measured (2026-12-29, `reviews.json` and `evipedia-corpus.jsonl`)
| Fact | Count |
|---|---|
| Reviews, each with its own address and DOI | 949 |
| Categories in the index | 32 |
| Fixed sections, present in every review | 22 of 22 |
| Benefits and risks, each under a level (High, Medium, Low, Speculative) | 17,285 |
| Rows "what to measure and why", all with the same 4 columns | 5,508 |
| Citations / distinct PubMed ids | 44,427 / 33,780 |
| Distinct names / names shared by more than one review | 7,880 / 563 |

So a program without AI can read every part. These counts describe that day; they are not constants for the code.

A sample of 61 names on PubChem showed that a name alone is not a safe key: 21 found the same single compound under the main name and another name, and 15 of those also had a name that pointed elsewhere; 9 of 10 botanicals had no compound at all. Codes therefore need a strict rule (design 4).

## What changes
1. A catalog of **interventions**, not only substances: also exercise, diets, procedures. Substances stay the table that protocols and products link to.
2. Each entry has a permanent address and is reachable from every side: category, name, benefit or risk, marker to measure, study.
3. Each import is a dated release that can be repeated and compared. Nothing disappears: what changed or was withdrawn stays readable.
4. The structure accepts a second source later (our own reviews with AI4L) without a new table.

## What stays out
- AI: none in the import or in the pages.
- Doses: the section "Therapeutic Protocol" is shown as the source wrote it, and no dose is extracted or proposed.
- Intervals of tests: the rows feed the search for rules of M05 (r1). They are not rules.
- Translation of the reviews: names in Italian and Chinese come from Wikidata; texts stay in English and say so. Our own grading and the link outcome–biomarker stay in M07.

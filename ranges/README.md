# Reference and optimal values

An open catalog: for each marker, which values are used as a reference, **who says so, for whom, and in which situation**. Ticket: see the [knowledge page](../docs/research/reference-and-optimal-values.md), which explains the choices.

This folder depends on nothing else in the project. It can be read by an AI, used by another program, or moved to a repository of its own.

## Import first, add only what is missing
1. **Whole open databases are imported** at a fixed version, without changing a number: [imports.json](imports.json) names them, [fetch.py](fetch.py) takes them.
2. **We add only what they do not have**: China, Europe, limits that hold with a medicine or a disease.
3. **What we find goes back to the authors**: errors, missing sources, new regions. Contacts wait for Fabio's yes.

| File | For |
|---|---|
| [imported/](imported/) | rows of other projects, with their licence and version |
| [CATALOG.md](CATALOG.md) | people and AI |
| [catalog.csv](catalog.csv) | spreadsheets and data tools |
| [rows.json](rows.json), [sources.json](sources.json) | our own additions; the only files to edit |
| [build.py](build.py) | checks everything and writes the first two |

## Five kinds of values, never mixed
| Kind | The question it answers | Example |
|---|---|---|
| `reference_interval` | Where do 95 in 100 healthy people fall? | creatinine in women 41–73 µmol/L, China |
| `population_percentiles` | Where do people of this country fall? | the same, measured in the United States |
| `decision_limit` | From which value does a doctor act or name a disease? | HbA1c 6.5% |
| `optimal` | Which value does somebody hold to be best? | ApoB under 60 mg/dL, Peter Attia |
| `context_limit` | What changes if I have this disease or take this medicine? | hematocrit over 54% during testosterone therapy |

## Rules
1. Every row has a source, a quotation that contains its numbers, a place in the source, and a day. `build.py` refuses a number that is not in the quotation.
2. Regions are `US`, `EU`, `CN` and `INT`. Rows that disagree stay side by side. Nothing is averaged.
3. A person's opinion can only be `optimal`, and always carries the name. Several people can disagree.
4. Sex, age and situation are part of the row. A missing one is written as missing in the source, not guessed.
5. `draft` rows are not shown to people. A row becomes `reviewed` after a second, independent reading.
6. `not found` is a result, and is written in the knowledge page.

## Licence
Code: AGPL-3.0-or-later. Data: every source keeps its own terms (`terms` in `sources.json`); NHANES percentiles are by LifeFrom, CC BY 4.0. The licence of our own selection is to be decided: CC BY 4.0 is proposed.

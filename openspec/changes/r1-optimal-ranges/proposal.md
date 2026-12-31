# R1 — Reference and optimal values, from their own project

Theme R1 of `docs/ROADMAP.md` (Fabio 2026-11-24, [#33](https://github.com/hackingbiology/biohackit/issues/33)), brought forward on 2026-12-31 ([#719](https://github.com/hackingbiology/biohackit/issues/719)). R1 asked for a research dataset with full provenance, under CC BY 4.0. It is now a project of its own: **[biomarkers-range](https://github.com/hackingbiology/biomarkers-range)**.

## Who defines what
| Subject | Defined in | Not here |
|---|---|---|
| Which values exist, who says so, sources, kinds, voices, rules, method, inventory | `biomarkers-range` | do not copy its rules or its numbers into OpenSpec |
| How the site stores, compares and shows a result against them | OpenSpec of biohack.it: `biomarkers-and-labs`, `domain-model`, `dashboards-and-doctor-view`, `measurement-planning` | do not describe pages there |
| The version in use and the way in | `docs/research/biomarkers-range.md` | |

## What changes for the site
1. The data come from the catalog at a fixed version. No range, limit or optimal value is typed in this repository.
2. Several optimal values for one marker are shown together, each with who states it. Until now one was picked.
3. The opinion of a named person can be shown as such. The present requirement refuses it, because an opinion has no population, endpoint or grade.
4. A value that holds only in a situation (a medicine, a disease) is a fourth thing beside the three ranges. It is shown only to a person who recorded that situation, and never replaces the others.
5. The percentile by sex and age, already required by `dashboards-and-doctor-view`, takes its distribution from the same catalog.

## What does not change
The three ranges stay distinct. No number comes from an AI. An optimal value without provenance is not shown. R1 asks that **a person checks each number before it is shown**: this stays.

## Effect on other changes
- `mvp1-first-release`, tasks 0.4 and part of 0.5: their ranges and thresholds come from the catalog, through task 2 below.
- `m09-dashboards-doctor-view`, task r1: ranges and safety thresholds come from there; groups, the trend rule and the uncertainty of PhenoAge stay in M09.
- `m01` TG4 built the tables: they are used, and extended by task 1.

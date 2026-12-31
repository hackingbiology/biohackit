# R1 tasks (all core)

The catalog itself is built in [biomarkers-range](https://github.com/hackingbiology/biomarkers-range), with its own roadmap and issues. Here only its use.

- [x] 0 State of the art, structure, rules, inventory and first rows, in their own project (2026-12-31)
- [ ] 1 Tables: several active optimal values for one analyte, voice and who states it, values in a situation. Extends the models of M01 TG4 and the review columns of `mvp1-first-release` 0.0; does not duplicate them. Scenarios: `several-optimal-values-stand-side-by-side`, `the-opinion-of-a-person-is-named-as-an-opinion`. After `mvp1-first-release` 0.0
- [ ] 2 Loader from `catalog.json` at the version of `docs/research/biomarkers-range.md` into the seed files, with a report of what is left out. Scenarios: `a-row-that-nobody-reviewed-is-not-used`, `the-same-version-gives-the-same-values`
- [ ] 3 Contracts M01, M02, M09 for the new answers, before the code of 4
- [ ] 4 Pages: optimal values side by side; limit in a situation. With the picture of `mvp1-first-release`. Scenarios: `a-limit-during-a-therapy-adds-to-the-ranges`, `without-the-situation-the-limit-is-not-shown`
- [ ] 5 Percentile by sex and age from the same catalog. After the first release

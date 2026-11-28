# x02 — Software landscape and feature taxonomy as a published research dataset

## Why
Fabio, 2026-11-28: the early research on online resources, databases, reusable software and equivalent products (`docs/analysis/competitive-landscape.html`: 88 products in 19 segments and a ~25-column feature matrix; `docs/ecosystem/*.md`: per-module reuse scans) must be reworked, brought up to date and turned into a structured, more advanced taxonomy with detailed analytic features. The result is itself a knowledge artifact that biohack.it publishes as part of its research.

Today the knowledge is spread across one static HTML page and ten Markdown scans, with yes/no cells and no per-cell evidence. It cannot be queried, versioned, cited or re-verified, and it goes stale.

## What changes
- **One dataset, many kinds of entry:** consumer products, open-source applications, libraries, databases and reference datasets, standards and terminologies, research initiatives and AI models (for example LingSante, AI4L). It lives in `data/landscape/`, one JSON file per entry, validated by a JSON Schema. There are no new dependencies.
- **A hierarchical feature taxonomy** (`data/landscape/taxonomy.json`): domain → capability → feature, with a stable id, definition and inclusion criteria for each node. It is derived from biohack.it's own capabilities (`openspec/specs/*`) and from features observed in other products. Every node maps to zero or more biohack.it requirements, so gaps can be computed in both directions.
- **Evidence for every cell:** each claim that an entry has a feature carries a value (`yes`, `partial`, `no` or `unknown`), a source URL, the fetch date and a short verbatim quotation. If no evidence was read, the value is `unknown`. Nothing is inferred from marketing tone, and no value is written by an LLM without a quotation.
- **Analytic facets per entry:** licence (SPDX); openness of code and data; hosting model (SaaS, self-hosted or local-first); data types handled; standards supported (FHIR, LOINC, UCUM, RxNorm, SNOMED, OMOP, IEEE 1752); export and API; pricing model; target user; maintenance signals (last release, commit activity, maintainers), each with a fetch date; privacy posture; AI use; and the reuse decision for biohack.it (adopt, integrate, learn-from, watch or avoid), with a link to the module scan.
- **Published outputs:** a filterable matrix and taxonomy browser on the docs site, downloadable JSON and CSV releases, a methodology document (`docs/research/landscape-method.md`), `CITATION.cff`, a changelog and versioned releases.
- **Freshness:** a watch task re-verifies entries whose evidence is older than 90 days and records what changed. The get-based watch is the first example.
- **Migration:** the 88 products and their segments from `competitive-landscape.html`, and every library, database and standard named in `docs/ecosystem/*.md`, become entries. The old cells are kept only as `unverified-legacy` until they have been re-verified with evidence.

## Decisions (defaults, not decisions — see docs/QUESTIONS.md Q165–Q168)
- **Dataset licence:** CC BY 4.0 for the dataset, so it can be cited and reused. Code stays under AGPL-3.0.
- **Facts only about other products:** no scoring, ranking or "better/worse" judgement in the dataset. Positioning text, if any, belongs in separate signed analysis documents.
- **Who may be named:** only products, organisations and public projects. Individual maintainers are not named, except as listed authors of a cited publication or repository.
- **External DOI:** no DOI (Zenodo) and no announcement without Fabio's OK, because both are outward actions.

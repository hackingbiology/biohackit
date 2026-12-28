# [review] Reference data cannot be populated through any shipped path, and catalog, terminology and protocol builder are not connected

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F7` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: high
- Evidence:
  - No code outside tests creates a `core.Biomarker` row (a hand-made Django fixture or a shell
    session would work; the repository provides neither). The seed format knows three models,
    none of them the analyte: `backend/terminology/seed/README.md:20`. The admin registers only the
    three range models (`backend/terminology/admin.py:6`), `backend/core/` has no `admin.py`, and
    no API route writes an analyte (`backend/terminology/urls.py:6-9`). Lab entry needs the row:
    `backend/core/views.py:228-232`.
  - "No data file is committed yet": `backend/terminology/seed/README.md:4`; the seeding task is
    open: `openspec/changes/m01-terminology-reference-data/tasks.md:26`. A migrated database has no
    analyte, no unit and no substance: `docs/QUESTIONS.md:694` (Q1398), `:692` (Q1397, "no bulk
    command exists").
  - The LOINC import fills `LoincTerm` only (`backend/terminology/models.py:198-231`); the search
    endpoint returns those terms (`backend/terminology/views.py:49-67`), but a term that is found
    cannot be used until a `Biomarker` with a unit and a source exists. Nothing links the two
    tables: the analyte repeats the code and the names as its own text columns
    (`backend/core/models.py:58-61`, `backend/terminology/models.py:206`). No page calls the two
    terminology endpoints at all (no match for `/api/terminology` under `frontend/src/lib`,
    `frontend/src/app`, `frontend/src/components`); the lab form asks the user to type a LOINC
    code (`frontend/src/app/labs/new/page.tsx:27-45`).
  - Substances are written by staff through the API only (`backend/substances/views.py:36-42`,
    `:77-78`), nothing is seeded (`openspec/changes/m03-interventions-protocols/proposal.md:32`),
    and staging hides the admin (`backend/biohackit/urls.py:21-22`).
  - Some reference data is not data at all but an empty constant in code: the table that binds
    the PhenoAge inputs to LOINC codes is `{}`, so the endpoint can only answer
    `analyte_not_mapped` (`backend/core/phenoage_binding.py:41-42`, `:102`).
- Why it matters: the demo run that accepted "0 lab records and 0 therapy records" names the
  missing unit rows as its first cause (`docs/DEMO-DATA.md:8-13`; `docs/QUESTIONS.md:688`, Q1395),
  so M02-M04 cannot be shown, and every module after them reads the same registries (panels,
  safety thresholds, percentile sources, evidence links). The open-data snapshot must also carry
  reference data for a clone to work (`openspec/specs/analytics-and-open-data/spec.md:17-23`).
- Suggested fix: treat reference data as a versioned product of its own. One sourced "reference
  pack" format (the existing loader is a good base) that covers analytes, units, conversions,
  ranges, panels, ratio definitions, get-based mappings, substances, codes and synonyms; applied
  idempotently by `biohackit serve`; exported with the open-data snapshot. Decide the relation
  `LoincTerm -> Biomarker` (a rule with a cited unit source, or curated rows). No value is to be
  invented for this: a pack row without a source is refused, as today.

Source: docs/audit/2026-12-27/cross/architecture.md

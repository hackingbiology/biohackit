# [review] Imports have no common pipeline: each format is its own pair of stateless endpoints

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F30` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - Two formats, four routes, two implementations (`backend/core/urls.py:17-20`). A preview is the
    full write path inside a transaction that is rolled back (`backend/core/lab_import.py:342-358`);
    a confirm uploads and parses the same file again (`backend/core/lab_import.py:361-401`,
    `backend/core/getbased_views.py:2-5`). Nothing is staged between the two steps, so a row
    cannot be corrected in the review; the file has to be edited and sent again.
  - The row vocabulary differs per format: `recognised | not_recognised | inferred`
    (`frontend/src/lib/labs.ts:13`) and `matched | not_recognised | not_imported`
    (`frontend/src/lib/labs.ts:148`).
  - Where an import came from is recorded in three fields of which one has a single allowed
    value and stays empty for a CSV import (`backend/core/models.py:185-198`, `:243-249`); the
    retained file is always named `.csv` (`backend/core/models.py:221-223`); its size is a 32-bit
    column (`backend/core/models.py:242`); format-specific provenance is a dedicated table per
    format (`backend/core/models.py:457-504`).
  - A file is read into memory and parsed inside the request (`backend/core/getbased_views.py:47`,
    `backend/core/lab_import.py:333-335`).
- Why it matters: the specifications add PDF and photo import with a learned template per
  laboratory (`openspec/specs/biomarkers-and-labs/spec.md:47-52`), wearable export files
  (`openspec/changes/s01-spec-discovery/specs/biomarkers-and-labs/spec.md:3-9`), raw files of
  six consumer DNA providers (`openspec/changes/s01-spec-discovery/specs/genomics/spec.md:3-4`)
  and the gVCF (`openspec/specs/genomics/spec.md:9-15`). As built, each of them is two more
  routes, one more review page, one more provenance table, and the large ones cannot be parsed
  inside a request at all.
- Suggested fix: one import batch entity (owner, format, parser version, file reference and
  hash, state: staged, confirmed, rolled back) with staged rows in one shape (status, reason
  code, proposed observation, provenance); parsers as plug-ins that fill staged rows, as jobs for
  large files (F21); one review API to list, correct, confirm and roll back.

Source: docs/audit/2026-12-27/cross/architecture.md

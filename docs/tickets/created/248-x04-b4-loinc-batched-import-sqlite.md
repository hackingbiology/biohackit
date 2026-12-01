# [X04] b4: LOINC import in batches on SQLite
Labels: autodev, feature
Milestone: X04
Parent:

Goal: the LOINC import writes each table in BATCH_SIZE batches (bulk_create / bulk_update, no update_or_create) inside its one transaction, and the search index is rebuilt once, so the full 2.83 release imports on the default SQLite database in minutes.

Spec: openspec/changes/x04-self-contained-runtime, requirement "LOINC import is fast on the embedded database".

Acceptance:
- Query count grows with the number of batches, not rows (test).
- Re-import: 0 created, same rows, same search result, one index rebuild (test).
- Measured time and file size of a real 2.83 import in docs/analysis/loinc-import-sqlite.md.

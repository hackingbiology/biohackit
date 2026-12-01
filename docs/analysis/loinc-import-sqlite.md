# LOINC 2.83 import on the default SQLite database

Measured for X04 b4 (2026-12-01). No LOINC content is committed; the release is the user-supplied, git-ignored `data/vendor/loinc/Loinc_2.83.zip`.

## Result

| Measure | Value |
|---|---|
| Wall time of `import_loinc` (zip extraction, parsing, batched writes, one FTS rebuild) | **96.5 s** |
| SQLite file after the import (includes the FTS5 indexes) | 383,578,112 bytes (about 366 MiB) |
| Earlier measurement with row-by-row `update_or_create` on PostgreSQL | about 53 min (figure from the task brief, not re-measured here) |

Rows written: LoincTerm 112,405; ConsumerName 69,960; LinguisticVariant (it-IT, zh-CN) 193,757; Part 74,937; PartLink 685,901; AnswerList 5,009; Answer 34,184; AnswerListLink 26,248 created and 3,815 counted as updated (the file repeats a key; the same count the row-by-row import gave).

## Command

Run once on a fresh data directory (a throwaway script that sets `BIOHACKIT_DATA_DIR` to an empty folder, unsets `DATABASE_URL`, runs `migrate`, then times):

    manage.py import_loinc data/vendor/loinc/Loinc_2.83.zip --release-version 2.83

Single run, one machine; treat it as an order of magnitude, not a benchmark.

## How

`terminology/loinc_importer.py` loads the existing keys of each table once, then `bulk_create`s new rows and `bulk_update`s changed ones in `BATCH_SIZE` (500) batches, all in the existing transaction. The command rebuilds the FTS index once after the import. The M01 LOINC release task 2 uses this path.

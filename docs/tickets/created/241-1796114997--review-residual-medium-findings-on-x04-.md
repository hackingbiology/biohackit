# [review] Residual medium findings on x04-b2b-drop-contrib-postgres-from-models-trigram

Labels: autodev

[
 {
  "file": "backend/tests/test_loinc_search.py",
  "line": 210,
  "severity": "medium",
  "claim": "The Postgres index tests cannot fail if install_indexes is never called or its SQL is wrong, because migrations 0005 and 0007 already create the same index names on a fresh database.",
  "fix": "In the test, drop each index in `_INDEXES` with `DROP INDEX IF EXISTS`. Then call `postgres.install_indexes(connection)` and assert every name appears in `pg_indexes`. Also compare `pg_get_indexdef`, or re-run the EXPLAIN assertions, so a wrong definition fails the test.",
  "confirmed": true,
  "reason": "I read lines 195-229 of the test file. `test_install_indexes_is_idempotent` calls `install_indexes` twice and asserts nothing. The index-presence check at line 213 only looks for names in `pg_indexes`, and it does so without dropping them first. Migration 0011 (read in full) calls `install_indexes` only through `RunPython`, which uses IF NOT EXISTS according to its docstring. I did not open 0005 or 0007. The claim that they create the same index names first rests on the finding and on 0011's own comment that existing databases keep their indexes. On that basis I could not find a way for either test to fail if the adapter-created indexes were missing or defined wrongly."
 }
]

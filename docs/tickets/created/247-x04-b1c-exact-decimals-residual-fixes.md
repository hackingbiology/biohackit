# [X04] b1 part 3: exact decimals on the SQLite default
Labels: autodev, feature
Milestone: X04
Parent:

Goal: no decimal is stored rounded on SQLite. Spec: self-contained-runtime::decimals-are-never-stored-rounded. Acceptance: wide values are refused with a field error; tests pass on SQLite and PostgreSQL.

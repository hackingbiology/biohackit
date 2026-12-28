# [review] The macro-split CHECK compares floats on SQLite and rejects valid plans

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/protocols/models.py:516-538` (`nutrition_plan_macros_sum_to_100`: `carbohydrate_percent = 100 - F("protein_percent") - F("fat_percent")`); `backend/protocols/migrations/0009_nutrition_plan_adherence.py:154-184`; `backend/protocols/nutrition.py:83-95,112-124` (exact `Decimal` sum, then `update_or_create`); `backend/protocols/therapy_views.py:32-36` (`_or_400` turns only `ValueError` into a 400); `backend/core/decimal_storage.py:4-6`; `backend/tests/test_nutrition_plan.py:95-112` (the only fractional split tested is 33.34 / 33.33 / 33.33).
- Why it matters: on SQLite the three percentages are stored as floating-point numbers, so the CHECK is evaluated in binary arithmetic. A split that adds up to exactly 100 in decimal can fail the equality. Arithmetic example (not a dietary value): carbohydrate 33.3, protein 33.3, fat 33.4 passes the Python check and is then refused by the database, because in doubles `100 - 33.3 - 33.4` is `33.300000000000004`. The tested split happens to be exact, which is why the suite is green. The `IntegrityError` is not caught, so the user gets a server error for a valid declaration; the same request succeeds on PostgreSQL.
- Suggested fix: do not test decimal equality inside a CHECK on SQLite. Either store the shares as integer hundredths and check `c + p + f = 10000` (exact on both engines), or relax the CHECK to a tolerance far below the two-decimal resolution and keep exactness in Python. Add a parametrised test with one-decimal splits on both databases.

Source: docs/audit/2026-12-27/cross/data-model.md

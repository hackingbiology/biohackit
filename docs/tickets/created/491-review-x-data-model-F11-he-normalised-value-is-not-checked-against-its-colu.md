# [review] The normalised value is not checked against its column; it can be stored rounded

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F11` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/core/models.py:422-445` (`_normalise` stores the product after `stored_exactly` only); `backend/core/decimal_storage.py:22-26` (the guard counts significant digits on SQLite and is always true on PostgreSQL); `backend/core/models.py:315-317` (`max_digits=30, decimal_places=12`); `backend/terminology/services.py:48` (the product is computed in the ambient 28-digit context, while `backend/core/views.py:538-546` widens it for the same call); `backend/tests/test_exact_decimals.py:108-125` (only the significant-digit case is tested); `openspec/changes/x04-self-contained-runtime/specs/self-contained-runtime/spec.md:107-112` ("SHALL never store a decimal rounded").
- Why it matters: a reported value may have 6 decimals and a factor 12, so a product can have up to 18. Nothing checks the 12-decimal limit of the column. Synthetic example with the factor of the repository's own test (`1.000000000001`, `backend/tests/test_exact_decimals.py:113`) and a value of 1.5 in a fictitious unit: the exact product has 13 decimals. PostgreSQL rounds it to 12 on insert without an error; on SQLite the value is stored and Django's converter rounds it to 12 on every read (applying the converter's rule, as written in the Django source, to this number with the standard `decimal` module gives 1.500000000002 for an exact product of 1.5000000000015). The two engines also round ties differently. The amounts are tiny, but the requirement is absolute, the stored number is no longer what "reported x factor" gives, and the in-memory object returned by `save()` differs from what is read back. The integer side of the column is not checked either; that failure mode has an abuse path and is described in the private note (S1).
- Suggested fix: in `_normalise`, compute in a local context wide enough for both operands, then keep the normalised pair only if the product fits the column exactly (decimals, integer digits, and the SQLite digit rule); otherwise leave it empty, as the spec says. Make `stored_exactly` take the field so every caller checks scale and precision. Add tests with a 12-decimal factor on both engines.

Source: docs/audit/2026-12-27/cross/data-model.md

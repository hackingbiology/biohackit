# Terminology API

Read-only endpoints under `/api/terminology/`. Source: `backend/terminology/views.py`, `backend/terminology/serializers.py`, `backend/terminology/urls.py`. Both use the default authentication of the API (JWT or the browser session cookie), so a request with no valid credentials is refused with `401`.

## `GET /api/terminology/loinc/?q=<text>`

Searches the imported LOINC terms by name words or by LOINC code. Throttled per scope `loinc_search` (default `60/min`, `LOINC_SEARCH_THROTTLE_RATE`); over the limit: `429`.

- `q` is required, at most 200 characters after trimming. A missing, empty or too long `q`: `400` with a message under `q`.
- Paginated: `page`, and `page_size` (default 20, at most 100).
- `200` lists terms, each with `loinc_num`, `long_common_name`, `short_name`, `component`, `system`, `property`, `scale_type`, `status` and `source` (`name`, `version`, `licence`, `url`, `retrieved_at`).

## `GET /api/terminology/biomarkers/<loinc_code>/ranges/`

Returns the ranges of one analyte, kept as three separate keys, each with its source: `reference`, `optimal` and `safety`, plus `biomarker` (`loinc_code`, `name`, `unit` as a UCUM code) and `value`. `optimal` is `null` unless its provenance is complete. Only `GET`, `HEAD` and `OPTIONS` are allowed.

Only rows **in use** are answered: each has the sentence of its source and a second review that confirmed it, or a named person who kept it after a contested review. A row without a review, or a contested one, is left out, and none of its numbers is sent. See "Reviewed rows" below.

- Optional `?value=<decimal>`: each range then carries a `status` computed in code. The value is taken to be in the analyte's unit; no unit conversion is done. A value that is not a finite decimal: `400` with a message under `value`.
- Each row of `safety` also has `unchecked_side`, with or without `?value=`: `low` or `high`, the side without a bound, or `null` when both bounds are stored. With one bound the status is never `within`: a value that does not pass the bound is `threshold_one_side_only`. Reference and optimal ranges keep `below`, `within` and `above`.
- An unknown `loinc_code`: `404`.

## Reviewed rows

Unit conversions, reference ranges, optimal ranges and safety thresholds extend `terminology.ReviewedModel` (`backend/terminology/models.py`; design: `openspec/changes/mvp1-first-release/design.md`, section 3).

- Each row can hold the quotation (`quote`), the SHA-256 of the text in which it was found and the day of that check, the origin (a person, or AI with the name of the tool), the review (tool, day, verdict, one sentence) and the person who resolved a contested row, with the day.
- `active_since` empty means "stored, not used". The database refuses an active row without a confirmed or resolved review, and two active rows with the same identity.
- Code reads these tables with `Model.objects.in_use()`, or with `Model.objects.awaiting_resolution()`, which gives only the identity of the contested rows that wait for a person. `backend/tests/test_reviewed_reads.py` fails when a module other than the loader and the admin reads them in another way.
- Rows stored before this rule have no review: they stay in the database and are not used.
- The admin shows the rows and changes none. A `Source` can be added there, but not changed or deleted once one of these rows cites it.
- Rows enter with `manage.py seed_reference`: format in `backend/terminology/seed/README.md`. Today it loads unit conversions; ranges and thresholds follow in part 2 of task 0.0.

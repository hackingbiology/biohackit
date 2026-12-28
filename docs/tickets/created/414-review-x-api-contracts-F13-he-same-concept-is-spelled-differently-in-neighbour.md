# [review] The same concept is spelled differently in neighbouring contracts

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence:
  - Inside a range: `within` in `GET /api/terminology/biomarkers/{loinc_code}/ranges/`
    (`backend/terminology/services.py:51-59`, `openspec/contracts/m01/api.json:325`) and in the
    plausibility of a result (`backend/core/plausibility.py:14`, `openspec/contracts/m02/api.json:1499`),
    but `inside` in `GET /api/labs/results/{pk}/ranges/` (`backend/core/result_ranges.py:50-55`,
    `openspec/contracts/m02/api.json:1647`).
  - A source has three shapes: five fields (`backend/terminology/serializers.py:23-26`,
    `openspec/contracts/m01/api.json:186`), the same plus `id` (`backend/core/views.py:86-94`,
    `openspec/contracts/m02/api.json:649`), and three fields (`backend/core/result_ranges.py:58-59`,
    `openspec/contracts/m02/api.json:666`).
  - Date-times: `…Z` where a datetime object goes through the framework encoder
    (`backend/core/views.py:175-176`, `:206`), `…+00:00` where the view calls `isoformat()`
    (`backend/protocols/views.py:92`, `backend/protocols/nutrition_views.py:41`,
    `backend/protocols/therapy_views.py:75`). Both are typed `date-time`.
  - Decimals as text: fixed scale (lab values, ranges, nutrition shares), normalised (therapy
    values, `backend/protocols/therapy.py:200`), as typed (protocol amounts), and mixed (F10).
  - `Error` and `AuthError` are copied into all five files because a reference must stay inside
    one file (`docs/CONTRACTS.md:159`).
- Why it matters: a page that shows both range endpoints needs two vocabularies for one idea (the
  frontend already has `statusInside` next to `within`), and every copy is a place to drift.
- Suggested fix: a short "common conventions" section in `docs/CONTRACTS.md` (one word for inside a
  range, one source shape, one date-time spelling, one decimal rule) and a test that the shared
  schemas are identical across files; align the outliers when their module is next touched.

Source: docs/audit/2026-12-27/cross/api-contracts.md

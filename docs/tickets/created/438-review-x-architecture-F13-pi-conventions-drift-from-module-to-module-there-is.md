# [review] API conventions drift from module to module; there is no version prefix

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F13` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - Namespaces do not follow the resources: therapies, nutrition and exercise under
    `/api/protocols/` (`backend/protocols/urls.py:7-27`); the daily log is served by the protocols
    app (`backend/biohackit/api_urls.py:19`); labs by an app named `core` (`:17`); account data
    under both `/api/auth/me/` and `/api/me/username` (`backend/accounts/urls.py:11-13`).
  - Three routes have no trailing slash, all others have one (`backend/accounts/urls.py:13-15`).
  - Lists: bare arrays without pagination (`backend/protocols/views.py:128-130`, `:161-166`,
    `:261-264`; `backend/substances/views.py:82-84`, `:155-156`, `:175-176`;
    `backend/protocols/therapy_views.py:88-92`, `:105-106`;
    `backend/substances/product_views.py:63-67`); DRF pages with three different size rules
    (`backend/core/views.py:278-279`, `backend/terminology/views.py:43-46`,
    `backend/protocols/therapy_views.py:136-139`); a hand-built page envelope
    (`backend/protocols/daily_log_views.py:107-118`); date-range envelopes
    (`backend/protocols/exercise_views.py:54-56`, `backend/protocols/nutrition_views.py:82-84`).
    The version list returns every snapshot of a protocol in one answer.
  - Marking a state: `POST .../state/` (`backend/protocols/daily_log_urls.py:9`), `PUT` on the
    resource (`backend/protocols/urls.py:24-27`), `PATCH .../validation/`
    (`backend/core/urls.py:16`).
  - Date-times: `...+00:00` where code calls `.isoformat()` (`backend/protocols/views.py:92`,
    `backend/protocols/therapy_views.py:75`) and `...Z` where a datetime is handed to the DRF
    encoder (`backend/core/views.py:175-176`, `:206`). `format` is not validated by the contract
    check (`docs/CONTRACTS.md:162-163`), so the tests cannot see it.
  - Numbers: decimals as text almost everywhere, floats in the PhenoAge answer
    (`backend/core/views.py:472-474`, `openspec/contracts/m02/api.json:1452-1453`).
  - Three vocabularies for "where is the value against a range": `below/within/above`
    (`backend/terminology/services.py:51-53`), `below/inside/above`
    (`backend/core/result_ranges.py:50-55`) and `within/outside/not_checked`
    (`backend/core/plausibility.py:14`).
  - Status codes: a bad date in a path is `400`, a bad kind in the same path is `404`
    (`backend/protocols/nutrition_views.py:52-56`, `backend/protocols/exercise_views.py:25-29`);
    `409` is used twice (`backend/core/views.py:353-357`, `backend/accounts/views.py:197-201`)
    while other conflicts are `400` (`docs/QUESTIONS.md:763`, Q1722); a `POST` that creates
    session rows answers `200` with a bare list where other creations answer `201`
    (`backend/protocols/therapy_views.py:161-166`).
  - No version in the path (`backend/biohackit/urls.py:18`); each contract says `"version": "1"`
    (`openspec/contracts/m00/api.json:5`).
- Why it matters: until now the only client is the web app built from the same commit. M11 (agent
  gateway) and M12 (researcher API, clones) add clients that cannot be redeployed with the server.
  The unpaginated public list is the entry point of discovery in M12.
- Suggested fix: write one normative "API conventions" page in OpenSpec (naming, slashes, verbs
  for state changes, one page envelope, one date-time and number format, status codes) and check
  it in the contract tool; move routes under `/api/v1/` now, while one client exists; give every
  list a page envelope by default.

Source: docs/audit/2026-12-27/cross/architecture.md

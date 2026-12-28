# [review] Lists follow three conventions, and nine of them cannot be paged without a breaking change

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F14` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence: bare JSON arrays with every row: `backend/substances/views.py:84`, `:156`, `:176`;
  `backend/substances/product_views.py:67`; `backend/protocols/views.py:130` (each protocol with all
  its facets), `:166` (each version with its whole snapshot and events), `:264` (the anonymous list
  of every published protocol); `backend/protocols/therapy_views.py:92`, `:106`. The framework page
  wrapper `{count, next, previous, results}`: `backend/core/views.py:309-311`,
  `backend/terminology/views.py:43-46`, `backend/protocols/therapy_views.py:153-159`. A third,
  hand-made wrapper with `sessions` instead of `results`: `backend/protocols/daily_log_views.py:109-118`.
- Why it matters: the contract fixes the bare array as the response type, so paging the public
  list or the catalog later breaks every client; `frontend/src/lib/substances.ts:47-52` already
  filters the whole catalog in the browser.
- Suggested fix: decide one list envelope now and use it for the lists that will grow (public
  protocols, substances, versions); the others can keep arrays with a stated upper bound.

Source: docs/audit/2026-12-27/cross/api-contracts.md

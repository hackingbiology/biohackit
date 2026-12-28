# [review] A mark can be cleared on two of the four markable resources, and most owned resources cannot be corrected or removed

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F24` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence:
  - Clearing a mark: nutrition days and exercise sessions have `DELETE`
    (`backend/protocols/urls.py:17-20`, `:24-27`); intakes and therapy sessions have only the
    `POST …/state/` route (`backend/protocols/daily_log_urls.py:9`, `backend/protocols/urls.py:11-14`),
    so a wrong tap can be changed to another state but never back to "not marked"
    (`frontend/src/lib/therapies.ts:174` says so).
  - No route to change or remove: a therapy type and a therapy (`backend/protocols/urls.py:7-9`:
    list, create, read); a product (`backend/substances/urls.py:8-9`: no `DELETE`); a protocol, also
    a draft or a fork made by mistake (`backend/protocols/urls.py:28-29`); a nutrition plan and an
    exercise profile (`:15`, `:22`: read and replace only); a typed lab report
    (`backend/core/views.py:353-357`: only an import can be removed).
- Why it matters: the same four state names behave differently per resource, which the pages must
  explain case by case; and the only way to remove a mistaken therapy, product or draft is to erase
  the whole account. Some of this is deliberate (versions and retracted results are kept for
  audit), but the contracts do not say which omissions are decisions.
- Suggested fix: add `DELETE` on the two state routes (or accept `state: null`) with the same
  semantics as the other two; state in each module's contract notes which resources are
  append-only on purpose, and add the missing edit and delete routes for the rest.

Source: docs/audit/2026-12-27/cross/api-contracts.md

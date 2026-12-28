# [review] Citations and notes around the contracts have drifted since the last change of the settings

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low**
- Evidence:
  - Every `settings.py` line cited in a contract is now six lines early and every `api_urls.py`
    line three: for example `openspec/contracts/m00/api.json:322` and
    `openspec/contracts/m02/api.json:504` cite `settings.py:239` for the session authentication (now
    line 245), `openspec/contracts/m01/api.json:11` cites `:247` for the `loinc_search` rate (now
    253), `openspec/contracts/m00/api.json:75` cites `:267` for token rotation (now 273),
    `openspec/contracts/m02/api.json:6` cites `api_urls.py:14` for the labs mount (now 17). The test
    only requires the cited line to be non-blank (`backend/tests/test_contract_m02.py:363-376`), so
    it still passes.
  - `docs/contracts/m02.md:16` lists `reports/` with `POST` only; the contract has the `GET` list
    since `openspec/contracts/m02/api.json:26`.
  - `docs/api-accounts.md:34` and `:42` say "`401` or `403`" where the contract and the tests fix
    `401`; `docs/api-daily-log.md:3` and `backend/protocols/daily_log_views.py:2` call the daily log
    read-only although `:60-91` writes an intake state.
  - `frontend/src/app/(auth)/sign-up/page.tsx:14-15` says an e-mail code creates the account;
    `docs/user-guide.md:10` and `backend/tests/test_user_guide_doc.py:140` say it does not.
- Suggested fix: cite symbols instead of line numbers (`settings.REST_FRAMEWORK`, a view class
  name, as the M04 contract already does), or make the citation test compare a quoted fragment of
  the line; correct the four texts.

Source: docs/audit/2026-12-27/cross/api-contracts.md

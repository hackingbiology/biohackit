# [review] Internationalisation is blocked by server-written English sentences

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F22` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: user-facing sentences are built on the server and sent as data: reminders
  (`backend/protocols/daily_schedule.py:62-68`, `backend/protocols/therapy_schedule.py:67-73`),
  draft hints (`backend/protocols/facets.py:239-257`), notes (`backend/protocols/views.py:22-25`,
  `backend/protocols/ingredient_totals.py:17-20`), erase choices
  (`backend/accounts/views.py:142-165`). The logged acknowledgment is an English sentence
  (`backend/protocols/services.py:40-43`), whatever language the user read. On the client all
  strings are one file of 2,493 lines in which most namespaces map Italian and Chinese to the
  English object (`frontend/src/lib/i18n.ts:1115-1116`, `:1889-1890`), and three places fix the
  locale to English (`frontend/src/app/today/page.tsx:76`, `:122`;
  `frontend/src/components/BottomNav.tsx:25`). Nothing formats a date or a number for the reader:
  no call to `Intl.DateTimeFormat` or `Intl.NumberFormat` exists under `frontend/src`, and a
  version time is printed as the raw API text (`frontend/src/components/ProtocolDetail.tsx:104`).
- Why it matters: the roadmap criterion is "i18n-ready (EN first, IT/ZH next)"
  (`docs/ROADMAP.md:14-15`). A consent record should show what the person actually read.
- Suggested fix: the API returns codes and parameters; texts live in the client catalogue; a
  consent record stores statement id, version and language; one string file per namespace and
  language.

Source: docs/audit/2026-12-27/cross/architecture.md

# [review] Error bodies have no common shape, and the pages recognise refusals by their English text

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **medium**
- Evidence — the same event, a JSON body that is not an object, has six answers:

  | Routes | Answer | Where |
  |---|---|---|
  | register, token, refresh | 400 `{"non_field_errors": ["…"]}` (list) | serializers; `openspec/contracts/m00/api.json:301` |
  | `POST /api/labs/reports/` | 400 `{"non_field_errors": "Send a JSON object."}` (text) | `backend/core/views.py:315-316` |
  | `PATCH /api/labs/results/{pk}/validation/` | 400 `{"validation_state": "…"}` | `backend/core/views.py:605-611` |
  | substances, products | 400 `{"detail": "Send a JSON object."}` | `backend/substances/views.py:71-74`, `backend/substances/product_views.py:41-44` |
  | protocols, therapies, daily log, nutrition, exercise | 400 `{"detail": "The body must be a JSON object."}` | `backend/protocols/views.py:110-113`, `backend/protocols/therapy_views.py:26-29` |
  | username, erase, demo sign-in, CSV import | 500 (known, `docs/CONTRACTS.md:47-49`, `docs/contracts/m02.md:70-72`) | `backend/accounts/views.py:113`, `:186`, `:69`; `backend/core/lab_import.py:87-92` |

- Evidence — a refused field has four spellings: a list of messages under the field (M00,
  `backend/accounts/views.py:29-30`); one text under the field (M01 to M04, for example
  `backend/core/views.py:62`, `backend/protocols/facets.py:42`); one text under `detail` for most
  M04 rules although the field is known (`backend/protocols/therapy_views.py:32-36`); a nested
  `results.<index>.<field>` list (`backend/core/views.py:268-275`, `:337-339`). Only one route has a
  stable code: `{"code", "detail"}` for the username (`backend/accounts/views.py:124-127`).
- Evidence — the pages therefore match English prose: `frontend/src/lib/therapies.ts:68-96`
  (nineteen patterns, five of them regular expressions on the sentence),
  `frontend/src/lib/nutrition.ts:82-95`, `frontend/src/lib/exercise.ts:62-73`,
  `frontend/src/app/intakes/IntakeRow.tsx:19-20`, and the acknowledgment statement is cut out of an
  error sentence (`frontend/src/components/ProtocolReasonAck.tsx:12`, `:68-71`;
  `backend/protocols/services.py:220-226`).
- Why it matters: rewording a backend message silently turns a translated, plain-language refusal
  into raw English (the frontend tests mock the sentences, so they keep passing); IT and ZH cannot
  be served from prose; each new page writes its own `refusalOf` (there are five copies).
- Suggested fix: one error envelope for every 400, for example
  `{"errors": [{"field": "start_date", "code": "invalid_date", "message": "…"}]}`, produced by one
  `EXCEPTION_HANDLER` (none is set in `backend/biohackit/settings.py:242-268`); keep `detail` for
  401, 403, 404, 429; give the acknowledgment its own response field; one shared frontend reader
  keyed on `code`. Migrate module by module with the contract tests as the safety net.

Source: docs/audit/2026-12-27/cross/api-contracts.md

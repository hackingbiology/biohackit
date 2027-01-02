# Drafts API

A draft is what a person's own AI read from labels, reports or a conversation. It is **kept apart**: it is not in the person's record, in their plan or in anything others can see. Only the person moves lab results from it into the record, by confirming them; products, intakes and profile cannot be confirmed yet (c1 part 2b). Contract: `openspec/contracts/drafts/api.json`. Rules: `openspec/changes/mvp1-first-release/design-drafts.md`. Source: `backend/drafts/`.

For the signed-in owner only (JWT or browser session with CSRF): a visitor gets `401`, another person's draft is `404`. Throttled per person, scope `drafts` (60/min, `DRAFTS_THROTTLE_RATE`; `429`). No AI is called. All text in a draft is untrusted: show it as plain text.

## `GET|POST /api/drafts/`

`GET` lists your drafts, the newest first, without their lines: at most 20.

`POST` takes `{"block": "<text>"}`: the `biohackit-draft/1` block as JSON text, in the format of `skills/biohackit/SKILL.md`. `201` with the new draft, or `200` with the open one when the same block was already sent. The parser is strict and stores nothing of a refused block. `400` is `{code, path}`, for example `{"code": "not_text", "path": "lab_reports[0].results[3].value"}`.

You can have 20 drafts, open and expired together. One more is `409` with `{"code": "too_many_drafts"}`: discard one first, nothing is removed for you.

Limits of a block: 65,536 bytes; 500 lines in all, or `too_many_lines` (the profile, each product, ingredient, report and result is a line); 50 results in a report and 50 items in any other list; 200 characters for a text, 1,000 for a note, a printed range and an item of `missing`.

## `GET|DELETE /api/drafts/<id>/`

`GET` returns `{id, state, version, created_at, expires_at, line_count, warning_count, missing, lines}`. `state` is `open`, or `expired` 7 days after `created_at`.

A line is `{id, kind, parent, values, original, origin, substance, biomarker, warnings, corrected_at, confirmation}`:

- `kind`: `profile`, `intake` (a product and how it is taken), `ingredient` (parent: its product), `lab_report`, `lab_result` (parent: its report).
- `values`: text, as sent; an empty text means "not known". `original`: the values as first sent, never changed.
- `origin`: `read`, `told`, `unreadable`, or `null` where the format states none.
- `substance`, `biomarker`: the catalog item, only for an exact match on an accepted name, or the marker that the person chose; otherwise `null`.
- `warnings`: `{code, field}`, with the codes `name_missing`, `name_not_matched`, `value_missing`, `value_unreadable`, `unit_missing`, `unit_unknown`, `date_missing`, `ingredients_missing`. Nothing is guessed or converted. A value with the origin `unreadable` is emptied.
- `confirmation`: `null` while the line is open; for a result in the record `{id, confirmed_at, undo_until, lab_report, lab_result}`.

`DELETE` discards the draft, open or expired: its rows are deleted (`204`). What was confirmed from it stays in the record.

## `PATCH /api/drafts/<id>/lines/<line_id>/`

Body `{"version": 1, "values": {"unit": "..."}}`: the version you read and only the fields to change. The line is checked and matched again, and the whole draft comes back with its new version. If the value or its unit changes, `origin` becomes `told`.

A `lab_result` also takes `"loinc_code": "..."`, the marker that the person chose from the list below; `values` may then be left out. The warning `name_not_matched` goes away; the name stays as sent, `origin` does not change, and the catalog learns no new name. The choice stays when the value or the unit is corrected; a changed name is matched again. `400` is `unknown_marker` for a code that is not in the list, and `unknown_key` on a line of another kind, both with the path `loinc_code`. Do not choose for the person: ask.

`409` is `{"code": "expired"}`, `{"code": "version_changed"}` (read the draft again first) or `{"code": "already_confirmed"}` (the line, or a result of this report, is in the record: undo the confirmation to change it).

## `GET /api/drafts/markers/`

Every marker of the site, by name: `[{"loinc_code": "...", "name": "..."}]`, and nothing else about it. Two markers can have the same name: show the code too.

## `POST /api/drafts/<id>/confirm/`

Stores the lab results the person chose in their record. Body: `{"version": 3, "lines": [12, 14]}`, the version you read and the ids of lines of kind `lab_result`; to confirm all, send all the ids. All the chosen lines are stored, or none.

`201` is `{confirmation: {id, confirmed_at, undo_until, lab_reports}, same_day, draft}`. Each drafted report with a chosen line makes one new report, readable at `/api/labs/reports/<id>/`: `origin` `import`, `import_name` `biohackit-draft/1`, results in the state `user_confirmed`, value and unit as sent. The sample day is stored at 12:00 UTC. `same_day` shows results already in the record for the same indicator and day with another value or unit; they stop nothing.

`400` is `{code, path}` for a wrong request, or `{"code": "lines_blocked", "lines": [{line, code, field}]}`:

| Code | Meaning |
|---|---|
| `not_a_lab_result` | a report, a product, an ingredient or a profile |
| `name_missing`, `name_not_matched` | no indicator found |
| `value_missing`, `value_unreadable`, `unit_missing` | nothing to store |
| `value_not_plain` | not a plain decimal number, such as `<0.10` or `1,50`; it is never converted |
| `date_missing`, `date_not_full` | the report needs the full day of the sample: correct its line |
| `refused_by_record` | refused by the rules of every lab result (`docs/api-labs.md`) |

`409` is `expired`, `version_changed`, `already_confirmed`, or `{"code": "already_in_record", "duplicates": [...], "same_day": [...]}`. A duplicate has the same indicator, day, value and unit as a result in the record (`lab_report`, `lab_result`, `validation_state`) or as another chosen line (`same_as_line`). Ask the person; to store it anyway, send the same request with `"accept_duplicates": [<line id>]`.

## `POST /api/drafts/confirmations/<id>/undo/`

No body. Within 24 hours of the confirmation it removes the reports which that confirmation created, and nothing else, and opens their lines again. `200` is `{lab_reports, draft}`: the ids removed, and the draft, or `null` if it was discarded. `409` is `undo_expired` after 24 hours, or `changed_since` if a result was changed, for example marked as disputed. A confirmation already undone is `404`.

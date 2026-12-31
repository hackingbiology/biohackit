# Drafts API

A draft is what a person's own AI read from labels, reports or a conversation. It is **kept apart**: it is not in the person's record, in their plan or in anything others can see. Confirming a draft does not exist yet (c1 part 2). Contract: `openspec/contracts/drafts/api.json`. Rules: `openspec/changes/mvp1-first-release/design-drafts.md`. Source: `backend/drafts/`.

For the signed-in owner only (JWT or browser session with CSRF): a visitor gets `401`, another person's draft is `404`. Throttled per person, scope `drafts` (60/min, `DRAFTS_THROTTLE_RATE`; `429`). No AI is called. All text in a draft is untrusted: show it as plain text.

## `GET|POST /api/drafts/`

`GET` lists your drafts, the newest first, without their lines: at most 20.

`POST` takes `{"block": "<text>"}`: the `biohackit-draft/1` block as JSON text, in the format of `skills/biohackit/SKILL.md`. `201` with the new draft, or `200` with the open one when the same block was already sent. The parser is strict and stores nothing of a refused block. `400` is `{code, path}`, for example `{"code": "not_text", "path": "lab_reports[0].results[3].value"}`.

You can have 20 drafts, open and expired together. One more is `409` with `{"code": "too_many_drafts"}`: discard one first, nothing is removed for you.

Limits of a block: 65,536 bytes; 500 lines in all, or `too_many_lines` (the profile, each product, ingredient, report and result is a line); 50 results in a report and 50 items in any other list; 200 characters for a text, 1,000 for a note, a printed range and an item of `missing`.

## `GET|DELETE /api/drafts/<id>/`

`GET` returns `{id, state, version, created_at, expires_at, line_count, warning_count, missing, lines}`. `state` is `open`, or `expired` 7 days after `created_at`.

A line is `{id, kind, parent, values, original, origin, substance, biomarker, warnings, corrected_at}`:

- `kind`: `profile`, `intake` (a product and how it is taken), `ingredient` (parent: its product), `lab_report`, `lab_result` (parent: its report).
- `values`: text, as sent; an empty text means "not known". `original`: the values as first sent, never changed.
- `origin`: `read`, `told`, `unreadable`, or `null` where the format states none.
- `substance`, `biomarker`: the catalog item, only for an exact match on an accepted name; otherwise `null`.
- `warnings`: `{code, field}`, with the codes `name_missing`, `name_not_matched`, `value_missing`, `value_unreadable`, `unit_missing`, `unit_unknown`, `date_missing`, `ingredients_missing`. Nothing is guessed or converted. A value with the origin `unreadable` is emptied.

`DELETE` discards the draft, open or expired: its rows are deleted (`204`).

## `PATCH /api/drafts/<id>/lines/<line_id>/`

Body `{"version": 1, "values": {"unit": "..."}}`: the version you read and only the fields to change. The line is checked and matched again, and the whole draft comes back with its new version. If the value or its unit changes, `origin` becomes `told`. `409` is `{"code": "expired"}` or `{"code": "version_changed"}`: in the second case read the draft again first.

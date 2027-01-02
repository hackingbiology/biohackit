# MVP 1 design — drafts (c1)

Taken from `docs/review/ai-chat-design.md`, sections 5, 6, 9, 10 and 12. What that page does not decide is a question with its default (Q2897 to Q2911, Q3197, Q3198). Requirements: `specs/agent-access/spec.md`. Contract: `openspec/contracts/drafts/api.json`.

## 1. What part 1 does
A signed-in person sends one `biohackit-draft/1` block (`skills/biohackit/SKILL.md`). It is checked, matched to the catalog and kept apart. The person can read it, correct a line, or discard it. The paste page (c3), the own AI (c7), PDF and photos use the same service, `backend/drafts/services.py`.

**Part 2** lets the person move lines into the record. Part 2a, for lab results, is in section 7. Part 2b (products, intakes, profile) waits for c1b: until then those lines do not leave the draft.

## 2. Two tables
| Table | Holds |
|---|---|
| `Draft` | owner (removed with the account), hash of the block, `missing` (words of the AI), version, number of lines and of warnings, created, expiry |
| `DraftLine` | position, kind, parent line, values, text first sent, origin, substance or indicator found, warnings, time of the correction |

| Kind | Values | Parent | Origin |
|---|---|---|---|
| `profile` | sex, birth_year, height, height_unit, weight, weight_unit | – | none: the format has no origin here (Q2904) |
| `intake` | action, brand, product, barcode, note; from `taken`: amount, unit, times, since, until, still_taking | – | of `taken` |
| `ingredient` | name, amount, unit, per | its intake | its own |
| `lab_report` | sample_date, laboratory | – | none |
| `lab_result` | name, value, unit, range_as_printed | its report | its own |

Every value is text; `still_taking` is true, false or `null`. `null` and a left-out field become empty text.

## 3. The parser
The block is JSON text. Refused, with a code and the place (`lab_reports[0].results[3].value`): a key that the format does not have or that is written twice, a number where text is expected, a wrong date, action or origin, a missing `action` or `origin`, text that cannot be stored. Only the first problem is given. `birth_year` may also be a whole number: no digit is lost (Q2903).

Limits: 50 results in a report (section 6 of the source page). The others are parameters of the code (Q2899, Q2900, Q3198): 65,536 bytes and 500 lines for a block, 50 items in any other list, 200 characters for a text, 1,000 for a note, a printed range and an item of `missing`.

## 4. Matching and warnings
- **Substance:** `resolve_name`, exact match on an accepted name with a code. Nothing is put in the staff review queue: a draft is never sent out, and the queue outlives the account (Q2905).
- **Indicator:** the rule of E01 for markers: a reviewed `BiomarkerSynonym` that belongs to one indicator only. The person can choose another one (section 8.1).
- **Unit:** the exact UCUM code or display text of a stored `Unit`. It is not checked for how a product is taken, where "capsule" is a good answer (Q2906).

| Warning | When |
|---|---|
| `name_missing`, `name_not_matched` | an ingredient or a result has no name, or one the catalog does not know |
| `value_missing` | no amount or value; for a product only when it is added |
| `value_unreadable` | the origin is `unreadable`: the value is emptied, the text first sent keeps what was there (Q2902) |
| `unit_missing`, `unit_unknown` | a value without a unit, or with one the site does not know |
| `date_missing` | a report without the date of the sample |
| `ingredients_missing` | a product that is added has no ingredients |

A warning never stops a draft. A match is not a judgement on the product.

## 5. Life of a draft
- The same block sent again returns the open draft (`200`, not `201`). "Same" means the same values in the same order, whatever the spaces and the order of the keys (Q2901).
- Each correction names the version it was made on; an old one gets `409`. It adds one to the version.
- A correction runs the same checks and the matching again. If it changes the value or its unit, the origin becomes `told`; an unreadable value stays unreadable until the person writes it (Q2907).
- After 7 days the state is `expired`: the draft can be read and discarded, not corrected. The same block sent again takes its place.
- Discarding deletes the rows (Q2908). What was confirmed from the draft stays in the record (section 7.5).
- A person has at most 20 drafts, open and expired together, because expired ones are kept (Q3197). One more gets `409` `too_many_drafts` until the person discards one; the same block sent again needs no new room. The list reads the two numbers stored on the draft, never its lines.

## 6. Safety
Every text is data: it is stored, compared with `=` and returned as JSON, never run, formatted into a query or sent to an AI. The draft is not part of the plan, of sharing or of any public answer. The rate limit is per person. No value is written to a log.

## 7. Part 2a: confirming lab results
Taken from sections 5 and 6 of `docs/review/ai-chat-design.md`. What that page leaves open is a question with its default (Q3397 to Q3413).

### 7.1 The request
`POST /api/drafts/<id>/confirm/` with `version`, `lines` (the id of each chosen result; "all" is all the ids, so nothing is confirmed unseen, Q3397) and, only when repeating a request, `accept_duplicates`. It is one transaction, one at a time for each person. The draft goes to its next version.

Each drafted report with at least one chosen line becomes **one new** `LabReport`: origin `import`, import name `biohackit-draft/1`, laboratory as sent. Confirming the other lines later makes another report (Q3398), so that an undo never touches an earlier confirmation. Results go through `core.views._create_result`, as typed and CSV results do, with the state `user_confirmed` (Q3399). No table of `core` changes.

### 7.2 What blocks
Every problem found on the chosen lines is named, and nothing is stored.

| Code | When |
|---|---|
| `not_a_lab_result` | the line is a report, a product, an ingredient or a profile |
| `name_missing`, `name_not_matched`, `value_missing`, `value_unreadable`, `unit_missing` | as in the warnings of section 4 |
| `value_not_plain` | not digits with at most one point and a minus in front: `<0.10`, `1,50`, `1e3` (Q3400) |
| `date_missing`, `date_not_full` | the report has no date of the sample, or only its month |
| `refused_by_record` | the save rules of a result say no: too many decimals, or an indicator that needs a method |

`unit_unknown` does not block: the record keeps such a unit as written and does not convert it (Q3401). The match is the one shown to the person; it is not made again (Q3402).

### 7.3 Dates
A full day is stored at 12:00 UTC (Q3403), because the record holds a moment and the report states a day. The receipt keeps the text as sent. No day is guessed: a missing or month-only date is corrected first, on the line of the report. A day in the future is not blocked, as for typed results (Q3404).

### 7.4 Already there
| Found | What happens |
|---|---|
| same indicator, day, value and unit in the record, or on another chosen line | `409` `already_in_record`; stored only if the line is in `accept_duplicates` |
| same indicator and day, other value or unit | shown in `same_day`, never blocks |

Values are compared as numbers (`4.5` is `4.50`), units as text, days in UTC. A get-based result has no moment, so its entry date is used. A result without any date is not compared (Q3405). Disputed and retracted results count too, and their state is shown (Q3406).

### 7.5 The receipt and the undo
Two tables of `drafts`: `Confirmation` (owner, draft, time, end of the undo) and `Receipt` (confirmation, draft line, result, origin, date and values as confirmed, with the range printed on the report). The record has no place yet for the printed range or for the origin: the receipt keeps them (Q3407).

A confirmed line shows its `confirmation`. It cannot be corrected or confirmed again, and the report line above it cannot be corrected: `409` `already_confirmed`.

`POST /api/drafts/confirmations/<id>/undo/`, before 24 hours have passed, deletes the reports of that confirmation and the receipts, and opens the lines again.

| Case | Default |
|---|---|
| 24 hours or more | `409` `undo_expired` |
| undone twice | `404`: the receipt is gone, because nothing is kept of what the person took back (Q3408) |
| draft discarded, or replaced after its expiry | the record stays; the undo still works, with no draft to open (Q3409) |
| draft expired, undo still open | the undo works; the lines are open in an expired draft, so they are read-only |
| report deleted elsewhere | its receipts go with it and its lines are open again; the undo removes what is left (Q3410) |
| a result changed since, for example disputed or retracted | `409` `changed_since`, nothing is removed; the whole report can still be deleted with `DELETE /api/labs/reports/<id>/` (Q3411) |
| account erased | confirmations and receipts go with it |

A draft whose lines are all confirmed still takes room among the 20 until it is discarded (Q3412). The demo draft of a persona is in section 8.2.

## 8. The two pages (c3 and c2, part 1)
From sections 5 and 9 of `docs/review/ai-chat-design.md`; open choices: Q3422 to Q3425. No new route, no AI. Words in EN, IT, ZH: `frontend/src/lib/drafts-strings.ts`.

| Page | Shows | States |
|---|---|---|
| `/drafts` "Paste from your AI" | text field (code marks around the text are removed, Q2909), drafts with expiry, link to `/start` | no drafts, empty field, refused (reason, place, code), too many drafts, no answer. The text stays in the field |
| `/drafts/review?id=` "Check and confirm" | lines by report and product: values, origin, match, warnings, as plain text | not there, expired, nothing ticked, blocked, already there, changed, saved, undone, undo refused, discarded |

- Nothing is ticked at the start. The request holds the ticked lines and the version read. `accept_duplicates` holds a line only after "Save (name) again anyway".
- A name that is twice in the draft shows its report and result number, on ticks and links.
- After `version_changed`, a lost answer or an undo with `404` the draft is read again, without ticks; the page says only what is known. Each save shows its undo and the end time.
- `same_day`: after the save, the page names each line with the value, unit and state of the other result in the record, and links to `/labs`. The advice on corrections says that a saved line is corrected only after its undo.
- A warning on the profile names its field, because a profile has two units.
- Part 2a: correcting a lab line (8.1). Part 2b (Q3425): the text first sent, `missing` and the report of a duplicate.
- No value is judged, compared with its range or coloured.

### 8.1 Correcting a lab line and choosing its marker
Almost no reviewed name exists yet (Q2745), so nearly every pasted result is `name_not_matched`, which blocks the save. The person chooses the marker. Open choices: Q4122 to Q4127 and Q4131.

**Routes.** `GET /api/drafts/markers/` gives code and name of each stored indicator, by name; signed-in only, throttle `drafts`. `PATCH` of a `lab_result` also takes `loinc_code`; `values` may then be left out. An unknown code is `400` `unknown_marker`, a code on another kind of line `400` `unknown_key`, both at `loinc_code`.

**What a choice does.** The line has that indicator and no `name_not_matched`; the name stays as sent, the origin does not change and no `BiomarkerSynonym` is added. The choice stays while the name stays the same; a changed name is matched again. No column marks a choice: a line that was already corrected keeps its indicator until its name changes (Q4123).

**The form.** "Correct (name)" is on each result that is not in the record and on each report without a saved result, only in an open draft. Result: name, value, unit, marker. Report: date, laboratory. Products and profile have none, because they cannot be saved yet. The list starts at "Not chosen", also when the line has a marker, which is named below it; each option has its code, because two markers may have the same name. Only the fields that the person typed in are sent, as typed.

| State | The page says | Then |
|---|---|---|
| saved | corrected in the draft, not in the record yet, all ticks removed | the form closes, the focus goes to the message |
| refused | reason and place, tied to the field | the form stays |
| version changed | the draft was loaded again, without ticks | the form stays; it is sent on the new version |
| expired, already confirmed | why | the text stays, it cannot be sent |
| no answer | we do not know if it was stored; the draft was loaded again, without ticks | the form stays; the person looks at the line first |
| signed out, too many requests, not there | why | the form and the draft stay on the page |
| ticked results saved while the form of one of them, or of its report, holds a change | nothing was saved, with a link to each of those forms | the person first saves or cancels the correction (Q4131) |
| nothing changed | nothing was sent | the form stays |
| list loading, not loaded, empty | so; "Load the list again" | the other fields work; after the button, the focus goes to the list or to the message |

After a refusal the focus goes to the message in the form. `?correct=<line id>` in the address opens the form of that line: the mobile gate sees it without a click (Q4126).

### 8.2 The demo draft
`data/demo/drafts.json`, marked synthetic, has one block for `self-tracker`. `load_demo` sends it through `create_draft` (`backend/demo/drafts.py`). Its three cases: a result to match by hand, one without a unit, one already in the record. In a new demo database no name is matched, so each of them first needs its marker (Q4129). Each load deletes the drafts and confirmations of the personas and makes the draft again, as it does with their other records (Q4128).

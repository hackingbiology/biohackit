# MVP 1 design — drafts (c1 part 1)

Taken from `docs/review/ai-chat-design.md`, sections 5, 6, 9, 10 and 12. What that page does not decide is a question with its default (Q2897 to Q2911, Q3197, Q3198). Requirements: `specs/agent-access/spec.md`. Contract: `openspec/contracts/drafts/api.json`.

## 1. What part 1 does
A signed-in person sends one `biohackit-draft/1` block (`skills/biohackit/SKILL.md`). It is checked, matched to the catalog and kept apart. The person can read it, correct a line, or discard it. The paste page (c3), the own AI (c7), PDF and photos use the same service, `backend/drafts/services.py`.

**Part 2** does the rest of c1: confirming all or some lines into real records, the question on a report or product that is already there, the checks for impossible values that need the record, and the 24-hour undo. Until then nothing leaves a draft.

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
- **Indicator:** the rule of E01 for markers: a reviewed `BiomarkerSynonym` that belongs to one indicator only.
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
- Discarding deletes the rows (Q2908).
- A person has at most 20 drafts, open and expired together, because expired ones are kept (Q3197). One more gets `409` `too_many_drafts` until the person discards one; the same block sent again needs no new room. The list reads the two numbers stored on the draft, never its lines.

## 6. Safety
Every text is data: it is stored, compared with `=` and returned as JSON, never run, formatted into a query or sent to an AI. The draft is not part of the plan, of sharing or of any public answer. The rate limit is per person. No value is written to a log.

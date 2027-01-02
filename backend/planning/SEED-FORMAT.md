# Rows of monitoring rules and preparations

How a file writes a row of `SafetyRule` (`safety_rule`) and of `PreparationRequirement`
(`preparation_requirement`). Code: `seed_rules.py` here and `../terminology/seed_quotes.py`. Design:
`openspec/changes/m05-daily-log-measurement-planning/design.md` 2 and
`openspec/changes/mvp1-first-release/design.md` 3 to 6.

`manage.py seed_reference [--dir PATH]` reads these rows, from the same directory as the other seed
files (`../terminology/seed/README.md`). `planning` registers both models in
`../terminology/seed_registry.py`, so `terminology` imports nothing from here. No real row is
committed yet: task r1 brings the first ones, and until then every plan says `no_safety_rules`.

## Example

Everything in it is invented: names, code, numbers and source.

```json
{"rows": [
  {"model": "safety_rule",
   "source": {"name": "INVENTED SOURCE", "version": "", "licence": "test only",
              "url": "https://example.org/invented", "retrieved_at": "2026-01-01"},
   "fields": {"substance": "substance-a", "biomarker": "0000-A",
              "reason": "INVENTED REASON",
              "interval_start": {"number": "2", "to": null, "unit": "weeks"},
              "interval": {"number": "5", "to": "7", "unit": "months"},
              "age_from": "41", "age_from_included": true,
              "age_to": "52", "age_to_included": true,
              "sex": null, "area": "us",
              "quote": "From 41 to 52 years, test Marker A every 2 weeks at first, then every 5 to 7 months.",
              "text_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
              "quote_checked_on": "2026-01-01",
              "origin": "ai", "origin_tool": "TEST TOOL A",
              "review_tool": "TEST TOOL B", "reviewed_on": "2026-01-02",
              "review_verdict": "confirmed", "review_text": "INVENTED REVIEW",
              "resolved_by": null, "resolved_on": null, "resolution": null}},
  {"model": "preparation_requirement",
   "source": {"name": "INVENTED SOURCE", "version": "", "licence": "test only",
              "url": "https://example.org/invented", "retrieved_at": "2026-01-01"},
   "fields": {"substance": null, "biomarker": "0000-A",
              "kind": "time_window", "window_start": "7:00", "window_end": "9:30",
              "text": "draw the sample between 7:00 and 9:30",
              "quote": "For Marker A, draw the sample between 7:00 and 9:30.",
              "text_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
              "quote_checked_on": "2026-01-01",
              "origin": "person", "origin_tool": null,
              "review_tool": "TEST TOOL B", "reviewed_on": "2026-01-02",
              "review_verdict": "contested", "review_text": "INVENTED DOUBT",
              "resolved_by": null, "resolved_on": null, "resolution": null}}
]}
```

The first rule is stored with 14 and 150 days, from 41 years (included) to 53 (excluded).

## Fields

Every key is present, also when it is `null`. Another key, or a missing one, is an error.

| Both models | |
|---|---|
| `substance` | slug of a live entry of the catalog that is linked to a substance. `null` in a rule = Safety Core. In a preparation: only and always for `washout` |
| `biomarker` | LOINC code of a stored biomarker |
| `quote` and the review | as in `../terminology/seed/README.md`, "Quotation and review of a conversion" |

| `safety_rule` | |
|---|---|
| `reason` | why the test is asked for. Code does not compare it with the quotation: the review does |
| `interval_start` | for initiation and titration; `null` in the Safety Core and when the source gives none |
| `interval` | for maintenance and the Safety Core; `null` when the source gives none |
| `age_from`, `age_to` | whole years as quoted, as strings, or `null` |
| `age_from_included`, `age_to_included` | `true` or `false` with a limit, `null` without one |
| `sex` | `M`, `F`, `I`, `X`, or `null` for everybody. `N` ("Prefer not to say") is refused (Q3626) |
| `area` | where the source is from: `us`, `eu`, `cn`, `international` (such as WHO) or `none` (a source of no area, such as a catalog entry). Never `null`. `eu` is a body of the Union or a European society. A national source of another country, also of a single member state, has no code and is refused (Q4172) |

| `preparation_requirement` | |
|---|---|
| `kind` | `fasting`, `not_fasting`, `time_window`, `washout` or `instruction` |
| `window_start`, `window_end` | only and always for `time_window`: 24-hour times as quoted, start before end |
| `text` | words of the quotation, unchanged |

**An interval** is `{"number", "to", "unit"}`, as the source writes it; code makes the days.

| The source says | The file says | Days |
|---|---|---|
| every 3 weeks | `"3"`, `null`, `"weeks"` | 21 |
| at 2-month intervals | `"2"`, `null`, `"month"` | 60 |
| every 5 to 7 months, every 5-7 months | `"5"`, `"7"`, `"months"` | 150, the shorter |
| every 14 months | `"14"`, `null`, `"months"` | 425: one year and two months |
| yearly | `null`, `null`, `"yearly"` | 365 |

A week is 7 days, a month 30, a year 365, and 12 months are one year (Q2852). Without a number only
these wordings are read: weekly, monthly, yearly, annually, every week, every month, every year
(Q3797). These rows are examples of the form, not of any real rule.

## Order of the checks

1. `proposal_problem(model, fields, text)`, before the review. `fields` holds the fields of the row
   and `quote`, no review field. It checks the keys, then the values and their numbers in the
   quotation, then the quotation in the text of the source.
2. `quotation_sha256(quote, text)` gives the hash for `text_sha256`.
3. `parse_row(model, fields)`, on the whole row: again the keys, the values and their numbers; only
   then the review.
4. `store_row(row, source, where)`, inside the transaction of the whole file: the catalog entry, the
   biomarker, the rows already stored.

Steps 1 and 2 are for whoever writes the file. `seed_reference` does this:

- **Order of the files.** By name, but files with a rule or a preparation come after all the others,
  because these rows need their analytes (Q3947). Do not put units or analytes in the same file:
  they would be loaded late too.
- **The whole file first.** It checks the `source` object and runs `parse_row` on every row. One bad
  row refuses the file, with an error such as `safety_rules.json row 3: fields.reason must be…`.
- **The quotation again.** When `source.url` is the page of an entry of the stored catalog, the
  quotation must be whole in one section, or in the conclusion, of a stored version of that entry
  (Q3948, Q3950). `http` or `https`, a last slash, a query and a fragment make no difference (Q3951).
  For any other source the text is not in the database: `text_sha256` and `quote_checked_on` say
  what was checked and when. The hash is not compared (Q3949).
- **Then it stores**, in one transaction for each file, and counts. A row that was already stored is
  counted as "updated", and is not changed. This holds also when its catalog entry was withdrawn
  later: an unchanged file still loads, and the report names the substance as without a rule (Q3950).
  A new row needs a live entry.
- **The report** names a substance under "substances without a rule" until a rule for it is in use. A
  contested or dropped rule, a Safety Core rule and a preparation do not count.

## What is refused

Each message names the field.

- A quotation that differs from the text by one word, or that cuts a word or a number of it, or
  numbers joined by a dash ("6 months" of "3 – 6 months"). Only runs of white space count as equal.
- A number that is not in the quotation, or is part of a longer one.
- An interval whose number and unit do not stand together; a number in words ("three months").
- The second part of a range given alone, with any dash or "to", "up to", "or", "and": the 6 of "3 to 6
  months", "3- to 6-month" and "three to 6 months"; the "yearly" of "every 6 months to yearly"; the
  6 of "monthly to every 6 months" and of "every 3 months to at least 6 months".
- An interval with a count above one before it: "twice yearly", "3 monthly", "two blood draws every
  year", "3 times every 6 months". A count is a number with at most five words, and no comma, between
  it and the interval. A number before a unit, "older" or "younger", or after "type", "stage", "age"
  or "aged", is not a count. Any other number there is refused too, as in "adults over 41 every 6
  months": code cannot tell (Q3809).
- A start interval longer than the maintenance one; an age band that holds no age.
- A rule without `area`, or with a code that is not in the list. Code cannot tell whether the area is
  the right one for the source: the review does.
- A time window that passes midnight, or whose quotation uses am or pm or names a part of the day
  ("morning", "evening", "下午", "晚上"). Store it as an `instruction` (Q3625, Q3802).
- A quotation that the stored text of the cited catalog entry does not hold.
- A substance or a biomarker that is not stored, and a new row for a withdrawn entry. Nothing is
  created for it.
- A row that differs from the stored one with the same identity, also in its review only. New versions
  come with part 2 of task 0.0 of `mvp1-first-release`.
- A usable rule, when an equally specific one in use of the same area (same count of age band and sex)
  can match the same person. This holds between two rows of one file too. Rules of two areas never refuse
  each other: each is stored, and the plan shows both.

Code cannot see everything. The review checks that the numbers mean what the row says: an interval and
not a duration or an age, years and not months, a limit included or not.

## What is stored

- A confirmed row, or a contested one that a named person kept: used from the day of loading.
- A contested row: stored and not used. The plan shows only its identity and the text of its review.
- A contested row that a person dropped: stored, not used and not shown.
- The same row twice: nothing changes.

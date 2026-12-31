# Seed files

`manage.py seed_reference [--dir PATH]` loads every `*.json` file in this directory
(sorted by name). No data file is committed yet: UCUM units arrive in M01 TG5 part B,
once the UCUM licence (Q9) is verified from the source.

## Format

```json
{"rows": [
  {"model": "unit",
   "source": {"name": "...", "version": "", "licence": "...", "url": "...", "retrieved_at": "2026-11-25"},
   "fields": {"ucum_code": "...", "display": "..."}},
  {"model": "unit_conversion",
   "source": {"...": "..."},
   "fields": {"from_unit": "<ucum_code>", "to_unit": "<ucum_code>", "factor": "0.01", "biomarker": null,
              "quote": "<the sentence of the source that states 0.01>",
              "text_sha256": "<64 hex>", "quote_checked_on": "2026-11-25",
              "origin": "ai", "origin_tool": "<name of the tool>",
              "review_tool": "<name of the tool>", "reviewed_on": "2026-11-26",
              "review_verdict": "confirmed", "review_text": "<one sentence>",
              "resolved_by": null, "resolved_on": null, "resolution": null}}
]}
```

- `model` is `unit`, `unit_conversion` or `getbased_marker_mapping`; unknown models, unknown or missing fields are errors.
- `source.name`, `licence`, `url`, `retrieved_at` (ISO date) are mandatory and non-blank;
  `version` is optional (stored as `""`).
- `factor` is a string, parsed as `Decimal`, never as a float. It must be > 0, have at most
  12 decimal places and at most 18 integer digits (the column limits); nothing is rounded.
- `ucum_code`, `display`, `from_unit`, `to_unit` and a non-null `biomarker` must be non-blank
  strings within the column length limits. `source.version` must be a string if present.
- `from_unit`/`to_unit` must already exist (earlier row or earlier file); `biomarker` is a
  `loinc_code` that must already exist, or `null`. Nothing is auto-created.

## Quotation and review of a conversion

A conversion is refused without the sentence of its source and its review (design:
`openspec/changes/mvp1-first-release/design.md`, sections 3 to 5). All the keys above are present.

- `quote`: the sentence, as the source writes it. `text_sha256` is the hash of the source text in
  which code found it, `quote_checked_on` the day of that check. The loader does not have the text:
  it does not repeat that check.
- `factor` is written in the quotation in the same way, as a whole number. It is refused when it is
  part of a longer number (`18` in `180`, `18.5`, `18·5`, `18 000`; `9.806` in `9.806 65`), of
  a fraction or mixed number (`18½`, `18 1/2`), a ratio (`1:18`), a power or a percentage, also
  with the full-width signs (`1／18`, `18％`), or when the quotation holds only its inverse. A factor quoted with a decimal comma is refused too.
- `origin`: `person` or `ai`. `origin_tool`: the name of the tool for `ai`, `null` for `person`.
- `review_tool`, `reviewed_on`, `review_verdict` (`confirmed` or `contested`), `review_text`: the
  second, separate review.
- `resolved_by`, `resolved_on`, `resolution`: all `null`, or all set and only for a contested row.
  `resolution` is `kept` (the row is used) or `dropped`.
- A confirmed or kept row is used from the day of loading. A contested one is stored and not used.
- A row that differs from the stored one with the same units and analyte is refused, also when only
  its review differs: new versions come with part 2 of task 0.0. Nothing is overwritten.

## get-based marker mapping rows

No mapping rows are committed (Q91): no LOINC code can be verified here. Each row must
cite the get-based catalogue file at a pinned commit (see
`docs/ecosystem/getbased-archive-format.md`). Placeholders only:

```json
{"model": "getbased_marker_mapping",
 "source": {"...": "..."},
 "fields": {"getbased_key": "<getbased marker key>", "kind": "measured",
            "biomarker": "<loinc_code>", "unit": "<ucum_code>",
            "unit_source_path": "<catalogue file path>",
            "unit_source_commit": "<40-hex commit>"}},
{"model": "getbased_marker_mapping",
 "source": {"...": "..."},
 "fields": {"getbased_key": "calculatedRatios.<name>", "kind": "calculated",
            "biomarker": null, "unit": null,
            "unit_source_path": null, "unit_source_commit": null}}
```

- Same rules as `core.GetbasedMarkerMapping`: `measured` needs an existing `biomarker`
  (`loinc_code`) and may not use a `calculatedRatios.` key; `calculated` has null
  biomarker, unit, path and commit. The unit, path and commit are all set or all null;
  the commit is 40 lowercase hex. `unit` is the `ucum_code` of an existing Unit.
- A measured row without a unit citation loads as is (the preview shows it as "not
  recognised: unit not verified"); `inspect_seed_dir` reports it as a warning.
- Upsert by `getbased_key`.

## Behaviour

- Natural keys: Source `(name, version)`, Unit `ucum_code`, UnitConversion
  `(from_unit, to_unit, biomarker)`. A Unit is updated; a stored conversion never is. Running
  twice changes nothing: the summary counts an unchanged row as "updated".
- A file is validated completely before writing, then written in one transaction: a bad
  row means nothing from that file is committed. Files processed earlier in the same run
  stay committed. A database error is reported with the file and row too.
- A Source `(name, version)` that already exists (in the DB or earlier in the run) is never
  modified: a row whose licence, url or retrieved_at differs is refused. Change provenance
  by using a new `version`.
- A restricted filename (see below) in the directory aborts the run before any write.
  Errors read like `units.json row 3: missing source.licence`.

## The first set and its report

`../data/mvp1_set.json` is not a seed file: nothing of it is stored in the database. It lists the 40
indicators and 51 substances of the first release (design section 2, #715). After loading,
`seed_reference` compares it with the database and prints what each name still lacks. The report
changes no row. The last real one is in `docs/research/mvp1-reference-data.md`.

- An indicator has `name`, `area`, `analytes`, and `reason`: why there are no analytes, else `null`.
- A substance has `name`, `group`, `slug`, `address`, `checked_on`, `reason` and `first_slice`.
  `slug` is written only after that live entry was found in an imported catalog; `address` is its
  page and `checked_on` the day of the check. Without an entry the three are `null` and `reason`
  says why. `first_slice` marks the 8 substances that the next batches start with.
- No LOINC code, unit, range, dose or interval goes there. Another key, a missing one or a repeated
  name is an error that names the file, and then no seed file is loaded.

The report has one line for each gap, also when it is 0:

- A substance is in one catalog line at most, the first that applies: without an entry; entry not
  live in this catalog (absent or withdrawn); entry of another kind, which cannot be linked; entry
  not linked. Whether it has a rule is a line of its own.
- An analyte has a verified code when exactly one biomarker has its name and the code of that
  biomarker is `ACTIVE` in the imported LOINC release (Q3552). Without that release no code counts.
- No table holds rules yet (M05 task b1), so every substance is listed as without a rule.

## Licence rule

Only openly licensed or explicitly permitted content, with the licence recorded in each
row's Source. Never SNOMED or the full LOINC table (Q9, Q10); `inspect_seed_dir`
(used by the command's tests) flags `Loinc.csv`, `LoincTable*`, `*Snomed*`, `sct2_*`, `der2_*`.

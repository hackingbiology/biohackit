# MVP 1 design — reference data

Part 1a. Only indicators, ranges, substances and monitoring rules. Screens and the words on them are in parts 1b to 1e. This page holds no value: each value comes from a source, through section 5.

## 1. Decisions
| # | Decision |
|---|---|
| D1 | Existing tables are reused. One new table, `IndicatorText`; one shared set of review columns. |
| D2 | Every number has a quotation. Code finds the quotation in the source and the number in the quotation. |
| D3 | A second, separate AI run confirms or contests. Only a confirmed row, or a contested one that a named person resolved, is used (Q2605). |
| D4 | AI works offline, on proposals. No AI call at run time. AI never changes a number. |
| D5 | Migrations insert nothing. Rows enter with `manage.py seed_reference`, from reviewed files. |
| D6 | A missing row is a normal state with its own code, never an empty space and never a guess. |

## 2. The first set
From #715, sections A and B. Being on the list is not advice.

**40 indicators**
| Area | Indicators |
|---|---|
| Sugars | HbA1c, glucose, insulin (HOMA-IR) |
| Fats | LDL, HDL, triglycerides, ApoB, Lp(a) |
| Liver | ALT, AST, GGT, bilirubin, alkaline phosphatase, albumin |
| Kidneys | creatinine/eGFR, cystatin C, urea, urine albumin/creatinine, uric acid |
| Blood and inflammation | blood count, ferritin and iron, high-sensitivity CRP, homocysteine |
| Vitamins and minerals | B12, folate, vitamin D, sodium, potassium, calcium, magnesium, zinc |
| Hormones | TSH/T4/T3, testosterone, estradiol, IGF-1, PSA |
| Muscle and body | CK, weight/waist, blood pressure, resting pulse |

An indicator is a line of the list. It may hold several analytes (blood count, thyroid, blood pressure). Each analyte is one `core.Biomarker` with its own code, unit and ranges.

**51 substances**
| Group | Substances |
|---|---|
| Medicines and hormones (18) | testosterone, rapamycin, metformin, acarbose, statins, ezetimibe, PCSK9 inhibitors, empagliflozin, semaglutide, tirzepatide, tadalafil, telmisartan, low-dose aspirin, low-dose naltrexone, finasteride, levothyroxine, estrogens, DHEA |
| Peptides (10) | BPC-157, TB-500, thymosin alpha-1, GHK-Cu, CJC-1295, ipamorelin, tesamorelin, epitalon, MOTS-c, retatrutide |
| Supplements (23) | creatine, omega-3, vitamin D, vitamin K2, magnesium, zinc, iron, B12, folate, NMN, NR, CoQ10, taurine, glycine, NAC, berberine, curcumin, melatonin, ashwagandha, collagen, spermidine, urolithin A, psyllium |

**Data file** `backend/terminology/data/mvp1_set.json` (task 0.1): for each indicator its area and analytes, for each substance the slug of its catalog entry. It holds no number. A slug is written only if that live entry exists in the imported catalog. The command of section 7 reports what is missing.

Two cases do not fit the tables as they are:
- **Testosterone.** #715 says its entry is `male_hrt`, a procedure. `catalog.Entry` may link only a `substance` entry (constraint `catalog_entry_only_substance_links`), so rules cannot reach it yet. Task 6.1 solves it (Q2855).
- **Groups:** statins, PCSK9 inhibitors, estrogens. A rule belongs to the substance of the group's entry. It applies when the person chose that entry. The site never infers that a product belongs to a group (Q2854).

## 3. Tables
| What | Table | Today | Change |
|---|---|---|---|
| Analyte | `core.Biomarker` | exists; code, unit and source are mandatory | none. `role` keeps the neutral filler of Q2646 |
| Area | `core.OrganSystemPanel` | exists; M09 D3 groups by it | none (Q2860) |
| Unit | `terminology.Unit` | exists | none |
| Conversion | `terminology.UnitConversion` | exists | review columns; its unique constraint holds for active rows only |
| Reference range | `terminology.ReferenceRange` | exists, with age, sex, ancestry | review columns |
| Optimal range | `terminology.OptimalRange` | exists | review columns; no row in the first set (Q2859) |
| Safety threshold | `terminology.SafetyThreshold` | exists | review columns; one active row for each analyte |
| Words on an indicator | `terminology.IndicatorText` | — | **new** |
| Monitoring rule | `planning.SafetyRule` | designed in M05 design 2, task b1 | review columns from the shared base; age and sex |
| Preparation (fasting…) | `planning.PreparationRequirement` | designed in M05 design 2, task b1 | review columns from the shared base |
| Substance | `substances.Substance`, linked from `catalog.Entry` | exist | none |
| What may influence an indicator | `catalog.MarkerRow` | exists, words of the source | none; shown by c1c |

**Review columns.** M05 design 2 already lists them for a rule: `quote`, `origin`, `origin_tool`, `review_tool`, `reviewed_on`, `review_verdict`, `review_text`, `resolved_by`, `resolved_on`, `active_since`. They become one abstract model, `terminology.ReviewedModel` (extends `SourcedModel`), with two more: `text_sha256`, the hash of the source text in which code found the quotation, and `quote_checked_on`. The constraints are those of M05. `active_since` empty = not used.

**Only rows in use count.** `ReviewedModel` has two shared queries. Every read outside the loader and the admin goes through one of them:
- `in_use()`: the rows whose `active_since` is set. Every number that is compared, converted, listed or shown comes from here.
- `awaiting_resolution()`: the contested rows that wait for a person (`resolved_by` and `active_since` empty, last version of their identity). It gives only the identity of the row and, for a rule or a preparation, its `review_text`, which M05 6.6 shows. It never gives a bound, a factor, an interval or the quotation. It serves only the codes `range_contested`, `threshold_contested` and `rule_contested` of section 8.

Today these read the tables directly; task 0.0 changes them all:
| File | Reads |
|---|---|
| `backend/terminology/selectors.py` | `applicable_reference_range`, `displayable_optimal_range` |
| `backend/terminology/services.py` | `normalize_value` (conversions) |
| `backend/terminology/views.py` | `BiomarkerRangesView` (ranges and thresholds) |
| `backend/core/result_ranges.py` | `_reference_row`, `_safety` |
| `backend/core/views.py` | `_plausibility` |

A test fails when any other backend module queries a reviewed table without one of the two. The route of the ranges and the plausibility check each have a test with a contested row. If M09 a3 is merged first, its variant is changed too.

**The admin only shows reviewed rows.** Today `backend/terminology/admin.py` lets staff edit ranges, thresholds and sources. Task 0.0 removes adding, changing and deleting there for every reviewed table: a row changes only through its file and the steps of section 5. A `Source` can still be added (a synonym needs one), but not changed or deleted once a reviewed row cites it.

**Identity and versions.** Rows with the same identity are versions of one row. At most one is active: a unique constraint on active rows only, where an empty field counts as a value.
| Row | Identity |
|---|---|
| Conversion | from unit, to unit, analyte |
| Reference range, optimal range | analyte, age band, sex, ancestry; for a reference range also laboratory and method |
| Safety threshold | analyte |
| `IndicatorText` | analyte, language |
| Rule | substance, analyte, age band, sex, area |
| Preparation | analyte, kind, substance |

- When the loader activates a version, it first clears `active_since` of the active one with the same identity, in the same transaction.
- If the identity itself changes (another age band), the new row names in `replaces` the identities it takes the place of. Those are cleared too.
- **A new version of a rule does not restart its due date.** A rule also has `first_active_on`: the day on which its identity first came into use. The loader sets it once. A new version, and a row that names old identities in `replaces`, take the earliest `first_active_on` of the rows they replace. M05 design 3.5 uses `first_active_on`, not `active_since`, as the start of the reason, so an overdue test stays overdue. A rule that was out of use for a time keeps its first day too: better a test called due than one hidden (Q2871).
- Old rows stay stored, not used. A file holds at most one usable version of an identity.
- A row found wrong, with no better one, is set to `contested` in its file, without a resolution, and stops being used at the next loading.
- A contested row that a person drops keeps `resolved_by` and has no `active_since`: it is neither in use nor waiting.

**`IndicatorText`:** `biomarker`, `language` (`en`, `it`, `zh`), `name`, `what` (what it is), `why` (why it matters), and the review columns. Unique on biomarker and language among active rows only, so that a contested new version can be stored beside the one in use. The quotation supports the English text; the review of a translation compares it with the English one. When `origin` is `ai`, the text is labelled as written by AI (Q2861). `BiomarkerSynonym` stays what it is: a name that links a marker of the catalog, reviewed by a person.

**Age and sex on a rule.** `SafetyRule` gets `age_min_years`, `age_max_years` and `sex`, with the meaning they have in `StratifiedRange`. M05 allows one active rule for a substance and an analyte; here it is one for the same substance, analyte, age band, sex and reference area (`area`, M05 design 2). A rule without a substance is part of the base for everybody of that age and sex. Task 0.0 corrects the M05 sentence in the same commit (Q2856).

## 4. What each row must have
| Row | Besides source, quotation and review |
|---|---|
| Analyte | LOINC code present in the imported release 2.83 and `ACTIVE`; long name as in the release; UCUM unit |
| Conversion | factor as quoted, in the direction the source gives it (code never inverts or derives one); for one analyte only when it depends on the substance measured |
| Reference range | low, high or both; unit; population as the source says; age band and sex if the source gives them; laboratory or method if it is tied to one |
| Safety threshold | low, high or both; unit; a quotation that holds every bound and says what the threshold is for; the statement `all_adults` (below) |
| Rule | reason; interval, only if the quotation states one |
| Preparation | kind and text, as the source states it |

- **Source** always has name, version, licence, address and retrieval date. The loader refuses a row without one (`backend/terminology/seed_loader.py`).
- **LOINC** content is not committed. The file holds only the code, the name and the notice (Q10). A code is looked up in the release, never recalled. If several codes fit, the reviewer sees all of them; with no single answer the analyte is not loaded (Q2853).
- **Units.** Bounds are stored in the analyte's unit (`RangeBase`). The file holds bound and unit as quoted. If the unit differs, code multiplies by the stored factor of that analyte; without a factor, or if the result would be rounded, the row is refused.
- **A low and a high threshold** of one analyte are one row, from one source; its quotation may be a longer passage. So `_safety` finds a single row and compares both bounds, and the critical value of M09 works as written: "stored" there means in use. A file that would leave two active thresholds for one analyte is refused. If the two bounds are only in different sources, one is stored, the report names the missing side and the person is told (next point) (Q2867).
- **A threshold with one bound** never answers `inside` (`within` in the M01 route). A value that is not beyond the stored bound gets the status `threshold_one_side_only`. The answer always holds `unchecked_side` (`low` or `high`), also when the status is `below`, `above` or `not_comparable`. This holds too when the source itself gives one bound only.
- **Conditions the site cannot check.** `SafetyThreshold` has no age, sex or population. The first set takes only a threshold that its source applies to adults in general: the file says `all_adults` and the review confirms it. One meant for an age, a sex, a pregnancy, a disease or a treatment is refused and reported. So is a reference range with a condition other than age, sex, ancestry, laboratory or method (Q2868).
- **Bounds included or not.** The file holds, for each bound of a range or threshold, whether it still belongs to the range, as the source words it: `low_included`, `high_included`. They are columns of `RangeBase` and `SafetyThreshold`; the loader refuses a bound without its flag. For a range "X to Y" both are true; for "below Y" `high_included` is false. For a threshold the range is what is *not* critical: "X or higher is critical" gives `high_included` false, "above X is critical" gives true. `status_of` and `range_status` compare with them, so a value equal to an excluded bound is `above` or `below`, never `inside`. A conversion of the unit does not change them. If the words do not say it, the review contests the row (Q2870).
- **Age limits.** The file holds each limit as quoted, and whether it is included: `age_from`, `age_from_included`, `age_to`, `age_to_included`. Code derives the columns, in completed years: `age_min_years` is `age_from` if included, else `age_from` + 1; `age_max_years`, which is excluded, is `age_to` + 1 if included, else `age_to`. Only whole years are taken. If the words do not say whether a limit is included, the review contests the row. The same holds for ranges and rules.
- **No ties between ranges.** Two active ranges of one analyte are refused at loading when one person and one report could match both and neither is more specific: same count of laboratory and method, same count of age, sex and ancestry. An age-only and a sex-only range are such a pair. So the selectors never meet a tie, which they answer with "no range".
- **Which sources** may support a range or a rule: Q2851. The "optimal range" column of Evipedia is never stored as a range: #715 found that it often holds ordinary reference ranges.
- **Calculated indicators** (HOMA-IR, eGFR) are taken as the report prints them. The site computes neither (Q2858).

## 5. From a source to a row
Offline, by the core team, in batches; one batch fits the normal weekly budget.

1. **Fetch.** Code downloads the source, or reads the stored text of the catalog entry, and keeps the plain text with its address, day and SHA-256. Nobody types it.
2. **Propose.** One AI run proposes a row and quotes the sentence that supports it. "Not found" is a valid answer and is kept.
3. **Check by code**, before any review:
   - the quotation is in the text, whole; only runs of white space are treated as equal;
   - each number of the row, as the file quotes it (bound, factor, age limit, interval), is in the quotation, as a whole number and not as part of another one. What code derives from it is not searched;
   - the unit of a bound is in the quotation; an interval becomes days by the fixed table of Q2852;
   - every field of section 4 is there.
4. **Review.** A second AI run sees the row, the quotation and the text around it. It does not see the reasoning of the first. It answers `confirmed` or `contested`, with one sentence. It checks what code cannot: same analyte and specimen, right population, direction of a factor, bounds and age limits included or not, a rule about monitoring and not about something else, no missing condition.
5. **Resolve.** A contested row is stored and not used. A named person of the team keeps it, or drops it; the name and the day are stored. Whoever wants another number starts again from step 2.
6. **Load.** `seed_reference` repeats every check that needs only the file. It repeats the check against the text too when the database holds it (catalog entries). For other sources it requires `text_sha256` and `quote_checked_on` (Q2850).

A change of source, quotation or number makes a new row, which passes all steps. Until it is confirmed the last confirmed row stays in use; then the new one takes its place (section 3, "Identity and versions").

**When a conversion changes** (new, replaced, or no longer in use), the loader acts in the same transaction (Q2869):
- For each result with that unit and an analyte that the factor serves, it computes the normalised value again from `reported_value`, with the factor now in use, by the rules of `LabResult._normalise`. Without a factor in use, the normalised value, unit and source are cleared and the result is `not_comparable`. The reported value, its unit and the validation state do not change.
- A range or threshold whose bounds were converted with that factor stops being in use, and the report names it. It comes back as a new version, through its own review.
- The report counts the results computed again and those cleared.

The proposals, with every "not found" and every contested row, are in `docs/research/mvp1-reference-data.md`, so that anyone can read what was left out and why.

## 6. How rules combine
The engine is M05 design 3.4 and 3.5; c1c designs the page. For the data:
- **Several rules of one substance** for an analyte (different age or sex): all those that apply to the person give their sentence. The interval is chosen only among the rules that have one usable for the person's phase by M05 3.4: `interval_days_start` for `initiation` and `titration`, `interval_days` for `maintenance`, the shorter stored one when no phase is declared. Of these the most specific rule wins. So neither a sentence without a number nor an interval for the other phase hides a usable one. If no rule has a usable interval, the code is `no_interval`. Two equally specific active rules that can apply to the same person are refused at loading.
- **Several areas** (United States, European Union, China; M05 design 3.4): the point above holds inside one area. Each area gives its own sentence and its own interval, with its name, and none is averaged or left out. If no area has a usable interval, the code is `no_interval`.
- **Several substances** for one analyte: one line, every reason, the shortest interval (#715, section 3).
- **Age or sex unknown:** only rules without that condition apply, and the plan says what is missing in the profile.
- **A sentence without a number** in the source ("regularly", "periodically") is stored as a rule without an interval.
- **A value out of range** is said, with how far out it is. It does not shorten an interval in this set (Q2857).

## 7. Loading
`seed_reference` learns the quotation and review fields for `unit_conversion`, and the models `biomarker`, `organ_system_panel`, `reference_range`, `safety_threshold`, `indicator_text`, `safety_rule` and `preparation_requirement`. As today, a file is validated whole and written in one transaction, and a second run changes nothing.

Staging runs it at each start (task 0.6), after the catalog is loaded. A failure is printed and the site starts with the rows it had.

At the end it prints, for the set of section 2: analytes loaded, analytes missing and why; analytes without a range, without a text in each language, without a safety threshold, with a threshold on one side only; substances without an entry, without a link, without a rule; contested rows. The same counts are in `docs/research/mvp1-reference-data.md`, with the rows refused for a condition and the condition of each: a refused row is not in the seed files.

A new installation holds no row until the command runs. So the M05 scenario "No rule is seeded and the plan says so" stays true. The M05 sentence "No Safety Core item and no safety rule SHALL be seeded" comes from Q2624, which Q2605 replaced; task 0.0 corrects it.

## 8. When a row is missing
The API sends the code; c1b and c1c fix the final words in three languages. No state says or suggests that everything is fine.

In the M02 answer a missing reference range or threshold keeps `status: no_range`, and the code is its `reason`; M09 passes the same reason on. `range_contested` and `threshold_contested` are used only when no row in use applies and one that would apply to this person waits for a resolution. The contracts change before the code (task 0.0a).

| Missing | Code | What the person is told |
|---|---|---|
| The indicator is not loaded | `indicator_not_loaded` | We do not have this indicator yet. Your value is kept. |
| No range for this analyte | `no_reference_range` | We have no range with a source. The range of your laboratory is shown if you entered it. |
| Ranges exist, none for this person | `no_range_for_person` | Our ranges do not cover your age or sex, or your profile does not say them. |
| The only range is contested | `range_contested` | A range is being checked. We do not use it yet. |
| No safety threshold | `no_safety_threshold` | We have no critical limit with a source for this indicator. Critical values are not checked. |
| The only threshold is contested | `threshold_contested` | A critical limit is being checked. Until then critical values are not checked for this indicator. |
| The threshold has one bound | `threshold_one_side_only`, `unchecked_side` | We only check values that are too low (or too high). We have no limit for the other side. |
| Unit without a conversion in use | `not_comparable` (exists) | We cannot compare this unit. Your value is shown as you entered it. |
| No text in this language | `no_text` | The English text, marked as English; without it, only the name. |
| Substance not linked | `not_linked` (M05) | We do not recognise this product. It was not checked. |
| Substance without a rule | `no_rule_for_substance` (M05) | We have no monitoring rule for this substance. That does not mean that nothing needs checking. |
| The only rule is contested | `rule_contested` (M05) | A rule is being checked. We do not use it yet. |
| No rule with a usable interval | `no_interval` (M05) | The source says to check this. We do not know how often. |
| No preparation | none stored | No preparation is recorded. Ask the laboratory. |

"We have no rule" and "the source says that no monitoring is needed" are different. The second is said only with a quoted source; this set has no row for it, so it is never said.

## 9. Tests
Tests use invented data ("Substance A", "Marker B", `0000-A`) and invented source texts. No test copies a real row. A test on the committed files checks their form, their sources and the numbers in the quotations, so a wrong file fails before it is loaded.

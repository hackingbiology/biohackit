# E01 design

## 1. Principles
- **Copy, do not rewrite.** Texts are stored as published. Every derived row (finding, marker row, citation) points to its entry and section.
- **One row, one address.** What a person can open has a stable public address.
- **Refuse, do not guess.** A review whose shape is not the expected one is imported whole with `structure_ok = false` and is listed in the release report; its parts are not derived.

## 2. Tables (app `backend/catalog/`)
| Table | Holds | Unique |
|---|---|---|
| `CatalogSource` | key (`evipedia`), name, licence, licence address, attribution sentence, home address | key |
| `Release` | source, fetched at, SHA-256 of the file, counts (new, changed, unchanged, withdrawn, shape not recognised), report | source + hash |
| `Category` | source, key, name, sentence, parent (null) | source + key |
| `Entry` | source, slug, name, kind, category, substance (null), state (`live`, `withdrawn`), current version | source + slug |
| `EntryVersion` | entry, release, content hash, DOI, number, published / modified / reviewed dates, conclusion, `structure_ok`, counts of findings by level | entry + hash |
| `EntryName` | entry, name, normalised name, `ambiguous` as the source says | entry + normalised name |
| `CompoundAnswer` | normalised name, name as asked, CIDs (none = PubChem says "not found"), address, fetch date | normalised name |
| `FailedLookup` | normalised name, reason, time of the last try; never read as an answer | normalised name |
| `CompoundResult` | entry, outcome of the rule, CID, CID of the code this rule wrote and still owns, what each name found, date | entry |
| `WikidataAnswer` | CID, items (none = no item holds it) each with its CIDs, UNII, ATC and names by language, fetch date | CID |
| `FailedCompoundLookup` | CID, reason, time of the last try; never read as an answer | CID |
| `WikidataRow` | the code or the synonym this rule wrote, as it was written (kind, text, address) | code; synonym |
| `Section` | version, key (one of the 22, or `whole`), order, text; the full text lives only here | version + key |
| `Finding` | version, side (`benefit`, `risk`), level (`high`, `medium`, `low`, `speculative`), order, title, normalised title, text, `conflicted`, `not_central_to` (the goal the source names) | version + side + order |
| `MarkerRow` | version, order, marker as written, range as written, why, notes, biomarker (null) | version + order |
| `BiomarkerSynonym` (app `backend/terminology/`) | biomarker, name, normalised name, language, source, reviewer, time of the review; empty until staff add names (Q2745) | biomarker + language + normalised name |
| `Study` | PubMed id, address (the title is on each citation: reviews name the same study differently) | address |
| `Citation` | version, study, order, label | version + order |

- `kind`: `substance`, `combination`, `practice`, `procedure`, `avoidance`, `comparison`, `unknown`. It comes from a reviewed table category → kind in a data file. A mixed category (`cancer`, `muscle`, `oral`, `detox`…) gives `unknown` until a line for that entry is added to the same file. The code never infers it from the name.
- Only `substance` entries can have a `Substance`.
- Derived rows belong to a version: an old version keeps its own findings.
- Indexes: normalised name, normalised title, side + level, biomarker, study. Lists have pages of 50; no page loads the full text of more than one entry.

## 3. Import: `manage.py import_evipedia`
1. Fetch the corpus, the index and the categories (one request each, named client). `--dir` reads local copies: tests and offline installations use it.
2. Same hash as the last release: stop, nothing written.
3. Validate every line, then write in one transaction. A new hash of an entry makes a new version; an equal one writes nothing.
4. An entry missing from the file becomes `withdrawn` and stays readable. If more than 5% of the live entries are missing, the import stops and writes nothing (a broken file, not a withdrawal); `--accept-withdrawals` overrides it.
5. The levels are read from the headings (`### High`, `### Medium`…), the marks from `Conflicted` and `Not Central to ‹goal›`. An unknown heading or mark sets `structure_ok = false`.
6. Text is Markdown from outside: raw HTML is dropped and only `https` links are kept when a page shows it.

The corpus (about 60 MB) is never committed. Tests use a small invented file with the same shape. A schedule is the installation's choice and is off by default.

## 4. Codes and names
**Command: `manage.py link_substances`**, by hand, after an import. It can be stopped and repeated.
1. Each live `substance` entry gets one `Substance`: the one it has; else a free one that this review named before; else the only free one with the same clear name (Q2671); else a new one. Its names become synonyms, language `en` (Q2670), source = address of the review. No text of the review is copied. A name over 200 characters is reported, not cut.
2. Each name is asked once to PubChem PUG REST (`/rest/pug/compound/name/cids/JSON?name=…`). The answer is stored at once in `CompoundAnswer`, outside `EntryName`, whose rows each import writes again. Only the answer `PUGREST.NotFound` counts as "not found"; any other failure stores no answer, only the name in `FailedLookup`: names that failed are asked after all the others, the one tried longest ago first. `--dir` reads saved answers (`answers.jsonl`) without the network; `--limit` asks at most that many names.
3. The code rule below is applied to the entries whose names were all answered.
4. Each CID that a live entry's substance holds is asked once to the Wikidata Query Service, in one query with the CID and the properties, never a name. The answer is stored at once in `WikidataAnswer`; a failure only in `FailedCompoundLookup`, with the same order as for the names. `--dir` reads `wikidata.jsonl` if it is there; `--limit` counts names and CIDs apart.
5. The Wikidata rule and the name rule below are applied, before the questions of step 4 and after them.

`--offline` runs only what needs no service: step 1, the name rule and the marker rule. It uses the Wikidata answers already stored, writes no code, and is refused together with `--dir` or `--limit`. Staging runs it at each start, before `load_demo`; the import and the questions to PubChem and Wikidata stay by hand. The demo personas point to an entry by its slug, never by a name (x05, Q3497).

Limits, read on 2026-12-29: "not make more than 5 requests per second", 30 seconds per request (`https://pubchem.ncbi.nlm.nih.gov/docs/programmatic-access`), 503 when busy (`/docs/pug-rest`), header `X-Throttling-Control` (`/docs/dynamic-request-throttling`). The command makes at most 2 per second, tries a name 4 times, waits a minute near the limit, and stops after 3 names in a row for which the service does not answer (no connection, 429, 5xx, a redirect, 401 or 403). Any other unusable reply refuses only that name and does not count. The requests name no project and no person.

Wikidata, read on 2026-12-29:
- Properties: `P662` "PubChem CID" (one to nine digits), `P652` "UNII", `P267` "ATC code" (`https://www.wikidata.org/wiki/Property:P662`, `…:P652`, `…:P267`).
- Limits (`https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual`): "One client (user agent + IP) is allowed 60 seconds of processing time each 60 seconds", "30 error queries per minute", "5 parallel queries per IP"; over them the answer is 429 with `Retry-After`, and a client that goes on can be banned for a time. The command sends one query at a time, waits 1 second before each, waits as long as `Retry-After` says up to 2 minutes, and ends the run if it says more. The other rules are those of PubChem above.
- Client name (`https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy`): scripts "should use an informative User-Agent string with contact information, or they may be blocked without notice". The command sends the generic name `catalog-name-lookup/1` without a contact, because it may name no project and no person (Q2695). Two queries with that name were answered on 2026-12-29.
- Licence (`https://www.wikidata.org/wiki/Wikidata:Licensing`): structured data are CC0.
- Languages: `mul` holds the default label for all languages (`https://www.wikidata.org/wiki/Help:Default_values_for_labels_and_aliases`); the Chinese codes are those of `https://www.wikidata.org/w/api.php?action=query&meta=wbcontentlanguages&wbclcontext=term`.

**Compound code (PubChem CID).** Written only when the main name gives exactly one compound **and** at least one other name of the entry gives the same one **and** no other name of the entry gives a different one. A name that gives several compounds counts as a different one. Everything else goes to the staff list `/api/catalog/code-review/` with what was found. The code has the address and the date of the main name's lookup and stays provisional. A CID typed by staff is never replaced; a CID this rule wrote is removed if a later name disagrees, also when staff added another CID meanwhile; a code whose number or source staff changed is theirs. Two entries with the same CID keep two substances, both with the code, and both are in the staff list (Q2673). No code is a normal state: a plant or a mixture has none, and the page says "No single compound", only when every name was looked up, none was found and the substance holds no CID. If staff typed a CID and no name is found, the sentence is not shown, and the next run puts the entry in the staff list (`stored_code_differs`).
**From the CID**, Wikidata (property P662, never a name) gives its item, UNII, ATC and the names in Italian and Chinese. If two items hold the same CID, or the item holds another CID too (Q2697), nothing is written. The CID is the only one of the substance, written by the rule or typed by staff; with two CIDs nothing is asked or written (Q2696).
- Codes have the address of the item and the date of the answer, and are provisional. An item may have several ATC codes: all are written. If it has several UNII, none is (Q2697). Where staff typed a code of a system, nothing of that system is added (Q2698).
- Italian and Chinese labels and aliases become synonyms with their language and the address of the item. They wait for a person. A name that several Chinese variants share is written once, `zh` first (Q2699). English and `mul` names are only compared, not written. A name over 200 characters is reported, not cut.
- When the CID goes or changes, the codes and names it gave are removed, except a row that staff changed and a name that a person approved. A substance that loses its entry keeps its CID and what comes from it.

**Which name resolves.** M03 asks for a reviewer for each name; with 7,880 names nobody will do it. Rule (Q2652): the main name of an entry, and another name that a second independent source gives for the same CID, are accepted by rule, with both sources stored and `accepted_by = rule`. The second source is Wikidata, in any of the languages asked. It does not count for a name that PubChem was not asked, that PubChem leads to another compound, or that Wikidata gives for another compound of the catalog too (Q2700). A name shared by two entries, or marked ambiguous by the source, never resolves by rule. The rest goes to the review list as today. A synonym resolves when it is reviewed or accepted by rule: one condition for the lookup and for the demo extraction. The rule is applied again at each import and each run, so a name that becomes shared stops resolving; a person's approval is separate and stays. An accepted name whose substance has no code is still answered `no_code` (Q2672).
**Biomarker of a marker row**: only when the whole marker, after `normalise_name`, equals a reviewed name in `BiomarkerSynonym` that belongs to exactly one biomarker. A row such as "ALT and AST" stays as written.
- Staff add the names in the Django admin; saving there is the review, and stores who and when. A name counts as reviewed by its time, so erasing the account of the reviewer does not undo it. Nothing is seeded: LOINC consumer names and `Biomarker.name` have no reviewer and are not used (Q2745). Until a person adds names, every row stays as written.
- The rule runs at each import that writes a release and at each `link_substances`, also with `--dir`, on the rows of all versions. It removes a link that no longer holds. Both commands print how many rows of the current versions are linked and how many are as written. A name changed in the admin has its effect at the next run (Q2747).

## 5. API (public, read only, limited per client)
`/api/catalog/entries/` (filters: `q`, `category`, `kind`), `/entries/<slug>/`, `/entries/<slug>/versions/`, `/entries/<slug>/versions/<n>/`, `/findings/?q=&side=&level=`, `/markers/?q=`, `/studies/<id>/`, `/code-review/` (staff only, shown on `/substances/review`), and `/api/catalog/` for the counts by category, the latest changes and the date of the last import. Contract: `openspec/contracts/e01/api.json`. Each answer that holds text carries source, address, licence and review date. An entry has `codes`: the codes its linked substance holds today, each with source, date and `provisional`, also in the answer for an old version. Each substance of `/api/substances/` has `catalog_entries` (slug, name, state): its entries that hold a version. Each marker has `biomarker`: null, or the LOINC code and the name of the linked biomarker.
Search (`q`) covers names and finding titles by word start, after `normalise_name`. No fuzzy ranking.

## 6. Pages
| Page | Content |
|---|---|
| `/catalog` | search, categories with their counts, latest changes |
| `/catalog?category=<key>` | the entries: name, first sentence of the conclusion, number of benefits and risks at each level, review date |
| `/catalog/<slug>` | name, other names, codes, conclusion, benefits and risks by level, what to measure, the sections with the same order and anchors as the source, studies, history, "Add to a protocol" when it is a substance |
| `/catalog/effects` | benefits and risks by name, strongest level first: which interventions report them, at which level |
| `/catalog/markers?q=<name>` | which interventions name this marker, and why |
| `/catalog/studies?id=<id>` | which entries cite this study, with the PubMed link |

- Every label of a level is a word, never only a colour. The levels are the source's: "Evidence level given by Evipedia".
- On every entry, at the top: "Evidence review by Evipedia (Forever Healthy), CC BY 4.0, reviewed on ‹date›", with the link. Next to it: "Written with AI by the source. Not medical advice."
- Empty: "The catalog has not been loaded yet." Withdrawn: "Evipedia no longer publishes this review. This is the last version we hold, of ‹date›." No match: "No entry has this name."
- `/catalog/<slug>?version=<n>` shows a stored version: "This is an old version of this review, of ‹date the source gives›", with a link to the current one. The codes are those of today and the page says so. A number that is not valid or not stored: "This page of the catalog does not exist."
- "Add to a protocol" (live entry with a linked substance) opens `/protocols/new?entry=<slug>`: one intervention with the name of the entry, no amount, unit or schedule, nothing saved until the person submits. The intervention holds no link to the substance (Q2795).
- `/substances` stays, and links each substance to its entry or entries.
- Pages are served by the single process like `/protocols/<id>`.

## 7. Scale
Measured on 2026-12-29 with the real file: 10 seconds and 93 MB on SQLite for 949 entries. A refresh in which every review changed adds about as much again, because old versions are kept.
Import and lists are tested on an invented file of 10,000 entries: the import is one transaction with batched writes; each list answers with a number of queries that does not grow with the entries. Full-text search inside the reviews is not built; if it is needed, it is a new decision.

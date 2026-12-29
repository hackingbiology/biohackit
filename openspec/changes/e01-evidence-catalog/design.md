# E01 design

## 1. Principles
- **Copy, do not rewrite.** Texts are stored as published. Every derived row (finding, marker row, citation) points to its entry and section.
- **One row, one address.** What a person can open has a stable public address.
- **Refuse, do not guess.** A review whose shape is not the expected one is imported whole with `structure_ok = false` and is listed in the release report; its parts are not derived.

## 2. Tables (app `backend/catalog/`)
| Table | Holds | Unique |
|---|---|---|
| `Source` | key (`evipedia`), name, licence, licence address, attribution sentence, home address | key |
| `Release` | source, fetched at, SHA-256 of the file, counts (new, changed, unchanged, withdrawn, shape not recognised), report | source + hash |
| `Category` | source, key, name, sentence, parent (null) | source + key |
| `Entry` | source, slug, name, kind, category, substance (null), state (`live`, `withdrawn`), current version | source + slug |
| `EntryVersion` | entry, release, content hash, DOI, published / modified / reviewed dates, conclusion, full text, `structure_ok` | entry + hash |
| `EntryName` | entry, name, normalised name, `ambiguous` as the source says | entry + normalised name |
| `Section` | version, key (one of the 22), order, text | version + key |
| `Finding` | version, side (`benefit`, `risk`), level (`high`, `medium`, `low`, `speculative`), order, title, normalised title, text, magnitude text, `conflicted`, `not_central` | version + side + order |
| `MarkerRow` | version, order, marker as written, range as written, why, notes, biomarker (null) | version + order |
| `Study` | PubMed id (null), address, title | address |
| `Citation` | version, study, order, label | version + order |

- `kind`: `substance`, `product`, `practice`, `procedure`, `avoidance`, `comparison`, `unknown`. It comes from a reviewed table category → kind in a data file. A mixed category (`cancer`, `muscle`, `oral`, `detox`…) gives `unknown` until a line for that entry is added to the same file. The code never infers it from the name.
- Only `substance` and `product` entries can have a `Substance`.
- Derived rows belong to a version: an old version keeps its own findings.
- Indexes: normalised name, normalised title, side + level, biomarker, study. Lists are paged by cursor; no page loads the full text of more than one entry.

## 3. Import: `manage.py import_evipedia`
1. Fetch the corpus, the index and the categories (one request each, named client, conditional request). `--file` reads local copies: tests and offline installations use it.
2. Same hash as the last release: stop, nothing written.
3. Validate every line, then write in one transaction. A new hash of an entry makes a new version; an equal one writes nothing.
4. An entry missing from the file becomes `withdrawn` and stays readable. If more than 5% of the live entries are missing, the import stops and writes nothing (a broken file, not a withdrawal); `--accept-withdrawals` overrides it.
5. The levels are read from the headings (`### High`, `### Medium`…), the marks from `Conflicted` and `Not Central to Health & Longevity`. An unknown heading sets `structure_ok = false`.
6. Text is Markdown from outside: raw HTML is dropped and only `https` links are kept when a page shows it.

The corpus (about 60 MB) is never committed. Tests use a small invented file with the same shape. A schedule is the installation's choice and is off by default.

## 4. Codes and names
**Compound code (PubChem CID).** Written only when the main name gives exactly one compound **and** at least one other name of the entry gives the same one **and** no other name of the entry gives a different one. Everything else goes to the review list with what was found. No code is a normal state: a plant or a mixture has none, and the page says "No single compound".
**From the CID**, Wikidata (property P662, never a name) gives its item, UNII, ATC and the names in Italian and Chinese. If two items hold the same CID, nothing is written.
**Which name resolves.** M03 asks for a reviewer for each name; with 7,880 names nobody will do it. Rule (Q2652): the main name of an entry, and another name that a second independent source gives for the same CID, are accepted by rule, with both sources stored and `accepted_by = rule`. A name shared by two entries, or marked ambiguous by the source, never resolves by rule. The rest goes to the review list as today.
**Biomarker of a marker row**: only by exact match on a reviewed synonym of the terminology tables (M01). A row such as "ALT and AST" stays as written.

## 5. API (public, read only, limited per client)
`/api/catalog/entries/` (filters: `q`, `category`, `kind`, `side`, `level`, `marker`, `study`), `/entries/<slug>/`, `/entries/<slug>/versions/`, `/entries/<slug>/versions/<n>/`, `/categories/`, `/findings/?q=&side=&level=`, `/markers/`, `/studies/<id>/`, `/releases/`. Each answer that holds text carries source, address, licence and review date.
Search (`q`) covers names and finding titles by word start, after `normalise_name`. No fuzzy ranking.

## 6. Pages
| Page | Content |
|---|---|
| `/catalog` | search, categories with their counts, latest changes |
| `/catalog/c/<category>` | the entries: name, first sentence of the conclusion, number of benefits and risks at each level, review date |
| `/catalog/<slug>` | name, other names, codes, conclusion, benefits and risks by level, what to measure, the sections with the same order and anchors as the source, studies, history, "Add to a protocol" when it is a substance |
| `/catalog/effects` | benefits and risks by name: which interventions report them, at which level |
| `/catalog/markers/<id>` | which interventions name this marker, and why |
| `/catalog/studies/<id>` | which entries cite this study, with the PubMed link |

- Every label of a level is a word, never only a colour. The levels are the source's: "Evidence level given by Evipedia".
- On every entry, at the top: "Evidence review by Evipedia (Forever Healthy), CC BY 4.0, reviewed on ‹date›", with the link. Next to it: "Written with AI by the source. Not medical advice."
- Empty: "The catalog has not been loaded yet." Withdrawn: "Evipedia no longer publishes this review. This is the last version we hold, of ‹date›." No match: "No entry has this name."
- `/substances` stays, and links each substance to its entry.
- Pages are served by the single process like `/protocols/<id>`.

## 7. Scale
Import and lists are tested on an invented file of 10,000 entries: the import is one transaction with batched writes; each list answers with a number of queries that does not grow with the entries. Full-text search inside the reviews is not built; if it is needed, it is a new decision.

# Evidence catalog API (E01)

Read only. Public, except `code-review`: no sign-in, no session or token is read. Limited per client (`CATALOG_THROTTLE_RATE`, default 120 per minute; over it the answer is `429`). Contract: `openspec/contracts/e01/api.json`.

Texts, levels and names are those of the source (Evipedia, Forever Healthy Foundation, CC BY 4.0). Each answer names the source and its licence: keep that credit, and the link to the original, wherever you show the text. The texts are Markdown from outside: treat them as untrusted. Nothing here is a dose, a safety rule or medical advice.

Lists hold 50 rows; `page` starts at 1. `q` finds rows in which each word starts a word of the name. A filter outside its list, or a wrong page number, is `400`.

## `GET /api/catalog/`

Number of live entries, sections with their counts, the ten latest changes, and `loaded_at` (`null` while nothing was imported).

## `GET /api/catalog/entries/`

Entries by name. Filters: `q` (main and other names), `category` (key of a category or of a section), `kind` (`substance`, `combination`, `practice`, `procedure`, `avoidance`, `comparison`, `unknown`).

## `GET /api/catalog/entries/<slug>/`

One entry, whole: names, conclusion, findings, marker rows, sections, citations. `biomarker` of a marker row: see `/markers/`. A withdrawn entry is still answered, with `state` `withdrawn`. `404` if unknown.

`substance` is the id in the substance registry, or `null`. `codes` holds the codes of that substance, each with `system` (`rxcui`, `pubchem_cid`, `unii`, `atc`), `code`, `source`, `fetched_on` and `provisional`; it is empty without a linked substance or without a code. `source` is an address or free text: make it a link only when it is an `https` address. `no_single_compound` is `true` only when every name of the entry was looked up on PubChem and none leads to a compound (a plant, a mixture), and the substance holds no PubChem code. `false` says nothing: the lookup may be incomplete, the names may not agree, or staff typed a code.

## `GET /api/catalog/entries/<slug>/versions/`

Every stored version, newest first.

## `GET /api/catalog/entries/<slug>/versions/<number>/`

One stored version, in the same shape as the entry. Its conclusion, findings, markers, sections, citations and dates are those of that version; the name, the state, `substance` and `codes` are those of today. `404` if there is no such version.

## `GET /api/catalog/findings/`

Which entries report a benefit or a risk, strongest level first. Filters: `q`, `side` (`benefit`, `risk`), `level` (`high`, `medium`, `low`, `speculative`).

## `GET /api/catalog/markers/`

Which entries name a marker, the reason and the range the source writes. Filter: `q`.

`biomarker` is the biomarker of this site that the marker names, with its LOINC code and name. It is `null`, and the marker stays as the source wrote it, unless the whole marker is a name that a person reviewed for exactly one biomarker. No such name comes with the software: until staff add them, every `biomarker` is `null`.

## `GET /api/catalog/studies/<id>/`

One cited study and the entries that cite it. `404` if unknown.

## `GET /api/catalog/code-review/`

Staff only (`401` or `403` for others). Entries a person should look at after `link_substances`: `outcome` says why no PubChem code was written (`only_main_name`, `main_name_not_found`, `main_name_several`, `names_disagree`, `stored_code_differs`: staff typed a code that the names do not lead to, also when no name leads to any), and `found` holds what each name gave. `agreed` appears only with `same_compound`: another substance holds the same code; the two were not merged. An entry with no compound and no code is complete and is not listed. Pages of 50. The page `/substances/review` shows this list, read only.

# Evidence catalog API (E01)

Public and read only: no sign-in, no session or token is read. Limited per client (`CATALOG_THROTTLE_RATE`, default 120 per minute; over it the answer is `429`). Contract: `openspec/contracts/e01/api.json`.

Texts, levels and names are those of the source (Evipedia, Forever Healthy Foundation, CC BY 4.0). Each answer names the source and its licence: keep that credit, and the link to the original, wherever you show the text. The texts are Markdown from outside: treat them as untrusted. Nothing here is a dose, a safety rule or medical advice.

Lists hold 50 rows; `page` starts at 1. `q` finds rows in which each word starts a word of the name. A filter outside its list, or a wrong page number, is `400`.

## `GET /api/catalog/`

Number of live entries, sections with their counts, the ten latest changes, and `loaded_at` (`null` while nothing was imported).

## `GET /api/catalog/entries/`

Entries by name. Filters: `q` (main and other names), `category` (key of a category or of a section), `kind` (`substance`, `combination`, `practice`, `procedure`, `avoidance`, `comparison`, `unknown`).

## `GET /api/catalog/entries/<slug>/`

One entry, whole: names, conclusion, findings, marker rows, sections, citations. A withdrawn entry is still answered, with `state` `withdrawn`. `404` if unknown.

## `GET /api/catalog/entries/<slug>/versions/`

Every stored version, newest first.

## `GET /api/catalog/entries/<slug>/versions/<number>/`

One stored version, in the same shape as the entry.

## `GET /api/catalog/findings/`

Which entries report a benefit or a risk, strongest level first. Filters: `q`, `side` (`benefit`, `risk`), `level` (`high`, `medium`, `low`, `speculative`).

## `GET /api/catalog/markers/`

Which entries name a marker, the reason and the range the source writes. Filter: `q`.

## `GET /api/catalog/studies/<id>/`

One cited study and the entries that cite it. `404` if unknown.

# M03 substances API (TG-a)

Any signed-in user can read. Only staff can create or edit (Q114): a non-staff user gets `403` on a write, an anonymous user gets `401` or `403` on everything. Session (with CSRF) or token auth as in the labs API. Nothing is seeded and no bulk terminology file is stored (Q105, Q106).

A substance has `name` (required), `substance_class` (free text, may be empty; when set it needs `class_source` and `class_fetched_on`, same rules as a code, and an empty class clears both) and `codes`. The answers also hold `catalog_entries`, read-only: the entries of the evidence catalog linked to the substance, as `{slug, name, state}` (`state` is `live` or `withdrawn`); the page of an entry is `/catalog/<slug>`. A code is `{system, code, source, fetched_on, provisional}`:

- `system` is `rxcui`, `pubchem_cid`, `unii` or `atc`.
- `code` is kept as entered after a strip. There is no format check, because no cited format rule exists yet (Q116).
- `source` is required: a code with no source is `400`. It says where the code came from.
- `fetched_on` is required, `YYYY-MM-DD`, not in the future.
- `provisional` is always `true` and read-only: a request that sends it is `400`, until Q105, Q106 and Q116 are answered.

## `GET|POST /api/substances/`

`GET` lists substances with their codes. `POST` (staff) creates one from `name`, optional `substance_class` and an optional `codes` list; any invalid code refuses the whole request (`400`, nothing created). Returns `201`.

## `GET|PATCH /api/substances/<id>/`

`GET` returns one substance, `404` if unknown. `PATCH` (staff) changes `name` and `substance_class`; codes are changed through the code routes.

## `POST /api/substances/<id>/codes/`

Staff only. Adds one code (`201`). The same system and code twice on one substance is `400`.

## `PATCH /api/substances/<id>/codes/<code_id>/`

Staff only. Corrects a code. The result must still have a source and a fetch date, or it is `400`. Changing `code`, `system` or `source` needs a new `fetched_on` in the same request (`400` otherwise). The same goes for `substance_class` or `class_source` on `PATCH /api/substances/<id>/`, which need `class_fetched_on`. Text fields refuse NUL characters with `400`.

## Products and declared ingredients (TG-e)

Owner-only (any signed-in user, for their own products; another user's product is `404`, anonymous is `401` or `403`). Nothing is seeded. A product is `{id, name, label_source, label_fetched_on, ingredients}`: `label_source` (what the label is, up to 300 characters) and `label_fetched_on` (`YYYY-MM-DD`, not in the future) are required, so a product without a label source is `400`. An ingredient is `{id, substance, amount_per_unit, unit, label_source}`: `substance` is the id of an existing substance, `amount_per_unit` a plain ASCII decimal string (at most 18 digits before and 12 after the point; anything that would need rounding is `400`) or `null` when the label gives none, `unit` is required with an amount, and `label_source` is required. A substance can appear once per product. Unknown fields are `400`. Product ingredients feed `GET /api/protocols/<id>/ingredient-totals/` (docs/api-protocols.md).

## `GET|POST /api/substances/products/`

`GET` lists your products with their ingredients. `POST` creates one (`201`) from `name`, `label_source` and `label_fetched_on`.

## `GET|PATCH /api/substances/products/<id>/`

`GET` returns one product. `PATCH` changes `name`, `label_source` and `label_fetched_on`; a new `label_source` needs a new `label_fetched_on` in the same request (`400` otherwise). There is no delete route: protocol versions keep the product id.

## `POST /api/substances/products/<id>/ingredients/`

Adds one declared ingredient (`201`). The same substance twice on one product is `400`.

## `PATCH|DELETE /api/substances/products/<id>/ingredients/<ingredient_id>/`

`PATCH` corrects `amount_per_unit`, `unit` and `label_source` (the substance cannot change; delete the row and add another); sending `amount_per_unit: null` and `unit: null` records that the label gives no amount. The result must still hold the rules above. `DELETE` removes the row (`204`).

## Synonyms and name resolution (TG-b)

A synonym is `{id, substance, name, language, source, reviewer, reviewed_at, accepted_by, accepted_on, accepted_sources}`. `language` is a BCP 47 tag kept as typed and `source` is required. The names of the evidence catalog are added by `manage.py link_substances`, and so are the Italian and Chinese names that Wikidata gives for the PubChem code of the substance, with the address of the item as `source`. A name resolves only by exact match, after case-folding and whitespace collapsing, on a synonym of exactly one substance that is **reviewed** or **accepted by rule** (`accepted_by` is `rule`, with its date and sources: the main name of one catalog entry, or a name of it that Wikidata gives for the same compound, held by no other entry and not marked ambiguous; Q2652). Every other outcome is `ambiguous` and queued. Text fields refuse NUL characters and over-long values with `400`.

## `GET|POST /api/substances/synonyms/`

Staff only (`403` for others). `POST` takes `substance` (id), `name` (max 200), `language` (max 35) and `source` (max 300). `reviewer`, `reviewed_at`, `normalised_name` and the three `accepted_` fields are set by the server: a request that sends one is `400`. The same name, language and substance twice is `400`. The new synonym is unreviewed.

## `POST /api/substances/synonyms/<id>/approve/`

Staff only. Sets `reviewer` to the requesting user and `reviewed_at` to now; a body is ignored. `400` if already reviewed.

## `GET /api/substances/review-queue/`

Staff only. Lists items with `status` `open` (default), `resolved` or `rejected` (`?status=`). An item has `submitted_name`, `language`, `reason` (`no_match`, `unreviewed_synonym`, `near_match`, `several_substances`, `no_code`: a resolvable synonym whose substance has no stored code), `candidate_substance_ids`, `status`, `resolved_by` and `resolved_substance`.

## `POST /api/substances/review-queue/<id>/resolve/` and `POST /api/substances/review-queue/<id>/reject/`

Staff only. `resolve` takes `{substance: <id>}` and closes an open item with that substance, recording who did it; it does not create a synonym. `reject` closes it without one. A closed item gives `400`.

## `POST /api/substances/resolve/`

Any signed-in user, throttled per user (scope `substance_resolve`, default 60/min, `SUBSTANCE_RESOLVE_THROTTLE_RATE`; `429` beyond it; Q125). A synonym counts as reviewed only while its reviewer account still exists (Q123). Body `{name, language?}`. Returns `{status, reason, substance, codes, review_item_id, candidates}`. `status` is `resolved` (with `substance` and its stored `codes`) or `ambiguous` (`substance` is `null`, `codes` empty, and the open queue item id is returned). Repeating a request reuses the open item. Near-match candidates use stdlib `difflib` with cutoff 0.8 over resolvable names and are only listed, never attached (Q117). `candidates` is filled only for staff users; for everyone else it is `[]` and only `review_item_id` is returned, so an unreviewed link never reaches end users. `language` is stored on the queue item and does not filter the match (Q118).

## Batch resolve and staged commit (TG-c)

All four routes below belong to the signed-in owner of the extraction: another user gets `404`, an anonymous request `401`. Nothing is attached to a protocol or substance, and no LLM or network call is made. The names are resolved by the same resolver as `/resolve/`, so each unresolved name also lands in the review queue.

## `POST /api/substances/extractions/`

Throttled per user (scope `substance_extraction`, default 60 names/min, `SUBSTANCE_EXTRACTION_THROTTLE_RATE`; `429` beyond it). Body `{entries: [{name, language?, proposed?}]}` with 1 to 50 entries (Q121); each entry uses one slot of the rate, so a batch of N names costs N (Q125). Returns `201` with `{id, created_at, committed_at, submitted, recognised, not_understood, items}`; the counts are computed by code and `submitted = recognised + not_understood`. Each item has `{id, submitted_name, language, status, substance, review_item_id, candidates, decision, decided_substance, decided_at, accepted_fields, notes, ambiguous}`. `status` is `resolved` (with `substance`) or `not_understood`. `candidates` (difflib near-matches, never resolved) is filled for staff only. Duplicate names are each counted and share one decision (Q120). A non-text name, an empty or over-long name (over 200), a NUL character or more than 50 entries is `400` and nothing is stored.

`proposed` is an optional `{field: value}` map from an extractor, checked by the constrained-column validator against `system`, `code` and `source` of the substance code model. A value is written to `accepted_fields` only if it is an exact member of the `system` enum or fits the field's maximum length. `notes` (free text, any length) goes to the item's `notes`. Any other value, an unknown field or a non-text value is listed in `ambiguous` as `{field, value, reason}` (`not_in_enum`, `too_long`, `not_text`, `unknown_field`) with the full original value, never truncated; the other fields and entries are still stored.

## `GET /api/substances/extractions/<id>/`

Returns the same object as the submit response, with the current decisions.

## `POST /api/substances/extractions/<id>/items/<item_id>/decide/`

Body `{decision: "corrected", substance: <id>}` or `{decision: "left_out"}`; only for a `not_understood` item of an uncommitted extraction (`400` otherwise, including an unknown substance). A correction is recorded with actor and time and creates no synonym (Q122). Can be changed until commit. Returns the item.

## `POST /api/substances/extractions/<id>/commit/`

`400` with a plain message while any not-understood item has no decision, or if already committed. Otherwise sets `committed_at` and returns the extraction (Q124).

## Browser page for reviewers

`/substances/review` (static page) uses `GET /api/substances/review-queue/`, `POST .../review-queue/<id>/resolve/` with `{substance}`, `POST .../review-queue/<id>/reject/`, `GET /api/substances/synonyms/`, `POST .../synonyms/<id>/approve/`, `GET /api/substances/` and `GET /api/catalog/code-review/` (read only, docs/api-catalog.md). A name is resolved only to a substance the reviewer chose; suggested substances are listed first and never preselected. A non-staff user gets the API's `403`, shown as a plain "reviewers only" sentence.

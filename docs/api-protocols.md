# M03 protocols API (TG-f part 1)

Owner-only. Session (with CSRF) or token auth as in the labs API. Another user's protocol, version or diff is `404`. Plain model, no new dependency (Q109). Nothing is seeded. Interventions are free text until the substance catalog exists (Q114).

Facets (all optional while the protocol is `draft`; unknown keys are a `400`):

- `interventions`: `[{name, amount, unit, schedule, basis, provenance, provenance_source}]`. `name` is required; `amount` is a decimal string (`"6"`, `"0.5"`), never a number, kept exactly as typed; an amount needs a `unit`. `name` and `unit` are stored as entered (no catalog or UCUM lookup yet).
  - `basis` (optional): `absolute` (default) or `per_body_weight`. `provenance` (optional): `human-derived` or `animal-derived`; it needs `provenance_source` (text, same limits as `name`, never truncated), and a source needs a provenance. A bad value, or a `provenance` without a source, is `400` naming the path, for example `interventions[0].basis`. Items stored before these keys existed read as `absolute` with empty provenance; nothing was rewritten.
  - A `per_body_weight` item without a `provenance` is accepted in `draft` (the response `missing` list asks for the provenance and its source). Leaving `draft`, or any later edit that holds such an item, is `400` (`interventions`): it is not accepted as a dose.
  - The response returns `amount` and `unit` exactly as stored plus `basis`, `provenance`, `provenance_source`; every `per_body_weight` item also has `absolute_dose: null`. No body weight is read and no absolute dose is ever computed from a per-weight value.
  - Route, formulation and product (TG-e, all optional, stored only when set): `route` is one of `oral`, `sublingual`, `topical`, `intranasal`, `inhaled`, `subcutaneous`, `intramuscular`, `other` (plain labels, not codes; Q130). `formulation` is free text of at most 100 characters; a longer value is `400`, never cut. `product_id` is the id of one of your products (`/api/substances/products/`); another user's or an unknown id is `400` (`interventions[0].product_id`). `units_per_day` is a plain ASCII decimal string above zero and needs `product_id`. A bad value is `400` naming the path, for example `interventions[0].route`. Route and formulation never set or change `amount`, and the OMOP export puts the route in `route_source_value` only. The response always shows `route`, `formulation`, `product_id` and `units_per_day` (empty or null when unset).
- `cycles`: `[{label, on_days, off_days}]` (whole days).
- `measures`: `[{loinc_code, purpose}]`, `purpose` is `efficacy`, `safety` or `baseline`. The code is stored as typed, not looked up yet.
- `goals`: `[text]`.

Planning keys (M05 design 2), all optional. They are stored and returned only when set; `null`, or `false` for a flag, means not set. A protocol stored without them reads as before.

- On an intervention:
  - `cadence`: the typed schedule, `{mode, times_per_day, days_of_week, interval_days}` with `mode` one of `daily`, `days_of_week`, `interval`. Only `mode` is required in a request; the answer always has the four keys. `interval_days` is 1 to 366 (Q2922). Nothing is read from the free-text `schedule`, which stays as you wrote it.
  - `cadence_start`: the first day, `YYYY-MM-DD`, only together with `cadence`. With `mode: interval` a `draft` may lack it; every version needs it (`400`, `interventions[0].cadence_start`), so that no later change shifts the days.
  - `as_needed`: `true` for something taken only when needed; refused together with `cadence`.
  - `substance_id`: the id of a substance of the catalog (`GET /api/substances/`); an unknown id is `400`. It is never matched from the name.
  - `phase`: `initiation`, `titration` or `maintenance`, as you declare it.
- On a measure: `interval_days`, a whole number from 1 to 366, your own choice of how often to repeat the test; `optional`: `true` for an optional test. No value is suggested.

A refused key is a `400` under its path, for example `interventions[0].cadence` or `measures[1].interval_days`. Adding or changing a planning key makes a new version like any other change, but does not move the start date of the exposure in the OMOP export. All of them are public when the protocol is published (Q2608). Which version was in effect on a day is answered by `backend/protocols/timeline.py`; no route serves it yet.

Other fields: `title`, `level` (`medical` or `research`, chosen by the user, never inferred), `state` (`draft`, `active`, `paused`, `completed`).

## `GET|POST /api/protocols/`

`GET` lists your protocols. `POST` creates a protocol in `draft` (`201`) from `title` plus any facets, `level`, `in_effect_since` (date), `history` (`analytic` default, or `synthesized`) and `lineage_note` (only with `history=synthesized`, else `400`). A draft response has `missing`: what is still absent in plain words (for example "No efficacy markers yet."); it never blocks the save. `origin` is `community` by default; `curated` is `403` unless the user is staff.

Already running: `already_running: true` needs `in_effect_since` (today or earlier) and `level`; it sets `tracked_since` to today, state `active`, and creates version 1 with reason "imported as already running" followed by your optional `reason` text. The response has `notes` saying that adding past measurements is invited, not required.

## `GET|PATCH /api/protocols/<id>/`

`GET` returns the protocol, `latest_version` (null in draft). `PATCH` while `draft` edits in place: no version, no reason, `in_effect_since`, `history` and `lineage_note` can change. Moving `state` to `active` leaves draft: it creates version 1 and needs a non-blank `reason` and a `level`, else `400` and the protocol stays `draft`. After that every change of `title`, `level`, `state` or a facet creates version N+1 with one change event per changed field, and a non-blank `reason` is mandatory (`400`, nothing created). A request that changes nothing is `400`. Allowed state moves: draft to active; active to paused or completed; paused to active or completed. The response has the protocol and, when one was created, `version`. Correcting the latest version is a new version, never an edit of it.

Heightened acknowledgment: moving to `active` (from `draft`, from `paused`, or through `already_running` on `POST`) is `400` (`acknowledge`, nothing created) when the protocol `level` is `research` or any item has `provenance: animal-derived`, unless the body has `acknowledge: true` (any other value is `400`). The error text includes the statement. With it, one append-only `ActivationAcknowledgment` is written in the same transaction (protocol, version, actor, time, level, the animal-derived item names, the statement shown). Resuming from `paused` asks again. On an already `active` protocol, an edit that newly makes it `research` or adds an animal-derived item name needs the same `acknowledge: true` (otherwise `400`) and logs one row; edits that add no new reason ask for nothing.

## `GET /api/protocols/<id>/versions/`

Every version, oldest first: `number`, `created_at`, `actor`, `reason`, `snapshot` (the tracked fields) and `events`: `[{field, old, new, timestamp, actor, reason}]`. `field` is a path such as `interventions[0].amount` or `state`.

## `GET /api/protocols/<id>/versions/<number>/`

One version. Read-only: there is no update or delete route, `PATCH`, `PUT` and `DELETE` return `405`, and the version stays as it was. In code, `save()` on an existing row, queryset `update()` and `delete()` raise.

## `GET /api/protocols/<id>/ingredient-totals/`

Owner-only. For the protocol as it stands now (Draft, or the latest version), the per-day total of **label contents** per substance. For each item with a `product_id` and `units_per_day`, each ingredient with a declared amount adds `amount_per_unit x units_per_day`, computed with `Decimal`, and only ingredients with exactly the same unit string are added together; different units are listed as separate totals and never converted (Q131). Response: `{protocol, kind: "label-contents-total", note, substances, items_without_units_per_day}`. Each substance has `totals` (`{unit, amount, contributions}`; a contribution has the product, its `label_source`, the ingredient's `ingredient_label_source`, `amount_per_unit`, `units_per_day`, `per_day`) and `without_amount`: ingredients whose label gives no amount, listed with `amount: null`, never summed and never estimated. Items with a product but no `units_per_day` are listed and contribute nothing. The response has no posology or dose field: it is a total of what the labels declare, not a recommendation. Totals follow the product's current label data. Left out: the intake schedule, the restock projection and the dose sanity check on the sum (no cited thresholds, Q126).

## `GET /api/protocols/taking/?date=YYYY-MM-DD`

Everything you take on one date, from all your protocols (page `/taking`; design: `openspec/changes/mvp1-first-release/design-taking.md`). Your own rows only; it writes nothing. A missing or wrong `date` is `400`. Response: `{date, in_use, paused, totals, not_counted}`, with codes and no sentence.

- `in_use` and `paused`: the interventions of the version in effect on that day, of the protocols that are active or paused on it. Drafts and completed protocols are left out. Each has `protocol`, `protocol_title`, `position` (its place in that version), `name`, `dose` (as stored; a dose per body weight has `absolute_dose: null`), `schedule` (your text), `cadence` (or `null`), `as_needed`, `product` and `substance` (`{id, name}` or `null`; the substance also has its `catalog_entries`), and `since`: the first day, in the unbroken stretch of versions that hold the substance, on which the protocol was active and the item had started. A change of dose or a later pause does not move it. A paused item that has never been in use has the day it is planned from: `cadence_start`, or the day it was added if that is later or no first day was given.
- `totals`: for each substance on the labels of the products in use, one amount for each unit, `{unit, amount, contributions}`, computed as in `ingredient-totals` above. Equal units are added, nothing is converted, and each contribution names its item with `protocol` and `position`. It is what the labels declare, not a recommended dose. `units_per_day` is used as you declared it, also for something not taken every day.
- `not_counted`: what is in use and adds nothing, with the first `reason` that holds: `not_started` (the first day that you gave, `cadence_start`, is after `date`; `since` is then that day), `as_needed`, `no_product`, `no_units_per_day`, `no_ingredients` (nothing of the label is recorded) or `no_label_amount` (the label gives no amount for the `substance` named; the other ingredients count). Paused items are never counted and are not named here.

## `GET /api/protocols/<id>/diff/?from=<n>&to=<m>`

Deterministic field-level diff of two versions (stdlib `difflib`, no AI). Returns `facets` (`interventions` = name, schedule, route, formulation, product and planning keys, `doses` = amount and unit per intervention, `cycles`, `measures`), each `{changed, unified}` with unified diff lines over the canonical JSON, and `changes`: `[{field, old, new}]`, for example `{"field": "doses[0].amount", "old": "6", "new": "8"}`. Missing or non-numeric `from`/`to` is `400`; an unknown version is `404`.

## `POST /api/protocols/<id>/publish/` and `POST /api/protocols/<id>/unpublish/`

Owner-only (another user's protocol is `404`). Body `{withheld_items, reason}` for publish, `{reason}` for unpublish; `reason` is mandatory (`400`). A protocol in `draft` is private and cannot be published (`400`). Publishing pins the latest version and is public by default: `withheld_items` (optional) lists item keys to keep out, in the form `interventions[0]` or `measures[1]` (position in the pinned version; an unknown key is `400`). Publishing again pins the then-latest version. If `withheld_items` is omitted, earlier withholds are kept when each withheld item is unchanged at its position, otherwise the request is `400`; an explicit `[]` clears them; until then the public view keeps showing the previously pinned version. Each publish, unpublish or withhold change writes a `ChangeEvent` (`field: publication`, old and new state, reason) on the pinned version; no version is ever edited. Unpublishing a protocol that is not published is `400`. Interventions and measures may carry `genomic: true`; a genomic item is never public, whatever `withheld_items` says, because no genomics heightened consent exists yet (Q134). Withholding is per item only (Q135). Nothing is seeded (Q133). During the trial of the first release publishing is stored and shows nothing to others (see the public routes below).

Every owner serializer (list, detail, version list, version detail) carries `origin` (`curated` or `community`; only staff can create `curated`) and `level`; the protocol also carries `published`.

## `GET /api/public/protocols/` and `GET /api/public/protocols/<id>/`

Anonymous, read-only, throttled (scope `public_protocols`, `PUBLIC_PROTOCOLS_THROTTLE_RATE`, default `60/min`, `429` over it). Only published protocols appear; a draft, an unpublished or another user's private protocol is `404` on detail and absent from the list. Each protocol is `{id, title, origin, level, state, published_version, cycles, goals, interventions, measures}` built from the pinned version (content), with `state` and `origin` read live (a paused protocol shows as paused): withheld and genomic items are absent (not masked), an intervention has no `product_id` or `units_per_day`, and there is no owner id or email. `forked_from` is `{protocol, version}` only while the fork's source is itself still published and readable by the caller, otherwise `null`.

During the trial of the first release (setting `BIOHACKIT_TRIAL`, on unless it is set to `false`) the list is `[]` and every detail is `404`, the same as for an unknown id. After the trial a published protocol appears only if its owner accepted that their data are public (no route stores this yet) and their account is public. The rule is in `backend/accounts/visibility.py`.

The throttle is keyed by `REMOTE_ADDR`. Set `DRF_NUM_PROXIES` to the number of reverse proxies in front of Django (default `0`) before `X-Forwarded-For` is trusted; otherwise the header cannot be used to dodge the limit.

## `POST /api/protocols/<id>/fork/`

Logged-in users only (`401` anonymous). Copies a published protocol into a new `draft` owned by the caller, with `origin: community` (also for a curated source) and the source's `level`. Only a protocol with an active publication can be forked; a draft, an unpublished, an unpublished-again or an unknown protocol is `404`, with no sign that it exists. A user may fork their own published protocol; during the trial of the first release only their own, and another person's is `404`. The copy takes `interventions` and `measures` from the **pinned published version**, minus the items the owner withheld and minus genomic items; each copied item keeps `basis`, `provenance`, `provenance_source`, `route`, `formulation`, `cadence`, `as_needed` and `substance_id`; the first day (`cadence_start`) and the `phase` belong to the other person and are left out, so a copied schedule by interval needs your own first day before you start. A measure keeps `interval_days` and `optional`. `product_id` (and `units_per_day`) is kept only if the product belongs to the caller, otherwise cleared. Cycles and goals are not copied. Returns `201` with the new protocol. Later edits version the copy only; the source, its versions, publication and change events never change (Q136-Q139).

Owner serializers carry `forked_from`: `null`, or `{protocol, version, version_id}` (source protocol id, pinned version number and id). It does not change when the source publishes a newer version. If the source's owner erases their account, the lineage becomes `null` and the fork stays.

## Therapies (M04 TG-g)

Source: `backend/protocols/therapy.py`, `backend/protocols/therapy_views.py`. Owner-only: another user's therapy type, therapy or session is `404`, and the lists show only your own rows. No therapy type, parameter, value or range is seeded (Q148): the catalog is empty until you add a type, and a type is visible only to you (Q201). Due sessions and their in-app reminders are read from `GET /api/daily-log/therapy-sessions/` (see `docs/api-daily-log.md`); there is no calendar model or export for sessions yet. A refused body is `400` with the reason under `detail` (or under the field name for a bad date or `therapy_type`). The `/therapies` page uses only the type, therapy and session-list routes below: it adds types and therapies, creates the pending sessions of a chosen date window (`from` and `to`, no default) and marks a session done, partial, skipped or missed; it offers no way to clear a state, because the API has none.

## `GET|POST /api/protocols/therapy-types/`

`POST {name, parameters: [{name, unit}]}` adds a therapy type to your catalog; `GET` lists your types as `{id, name, parameters}`. A parameter has a name and a unit (a UCUM code stored as given, not validated or converted) and nothing else: any other key, such as a default, a minimum or a maximum, is refused. A blank name or unit, two parameters with the same name, or a type name you already use is refused. You can have at most 100 types, each with at most 50 parameters (Q211). A type and its parameters cannot be changed after creation (Q204).

## `GET|POST /api/protocols/therapies/`

`POST {therapy_type, cadence, start_date, values: [{parameter, value, unit}]}` configures a therapy. `therapy_type` is the id of one of your types. `cadence` is the typed cadence (`mode` `daily`, `days_of_week` or `interval`, with `times_per_day`, `days_of_week` as ISO weekdays 1–7, `interval_days`). `value` is a plain decimal string such as `"1.5"` or `"-3"` (at most 20 digits before and 10 after the point). A value may be below zero, for example a temperature: no parameter has a lowest or highest permitted value (Q209). Refused: a value for a parameter the type does not define; a value with a missing or blank unit; a unit that is not exactly the unit of the parameter definition (Q202); two values for one parameter. Values are optional: a parameter without a value is simply not stored, and nothing fills it in (Q205). `GET` lists your therapies as `{id, therapy_type, therapy_type_name, cadence, start_date, values}`. You can have at most 50 therapies (Q211). A therapy has no update route (Q204).

## `GET /api/protocols/therapies/<id>/`

One of your therapies, in the same shape as the list.

## `GET|POST /api/protocols/therapies/<id>/sessions/`

`POST {from, to}` (dates, at most 366 days) creates the sessions that the cadence makes due in that window and that do not exist yet, and returns the sessions of the window. Every new session is pending: `state` is `null`. Calling it again adds no duplicate and changes no state. A window that ends more than 366 days after today, or starts more than 366 days before today, is refused (the therapy's `start_date` itself may be older). A therapy stores at most 10,000 sessions; a request that would go over is refused and stores nothing (Q211). Creating sessions is limited to 10 requests per minute for each user (setting `THERAPY_SESSIONS_THROTTLE_RATE`); a request over the limit gets `429` (Q210). These are storage limits, not scientific ones. `GET` lists the stored sessions of the therapy in pages, oldest first: `{count, next, previous, results}`, with `page` and `page_size` (default 100, at most 500). A session is `{id, therapy, due_date, occurrence_index, state, state_set_at}`.

## `POST /api/protocols/therapy-sessions/<id>/state/`

`{state}` with `done`, `partial`, `skipped` or `missed` (Q150) sets the state of one of your sessions and records who set it and when. Nothing else ever sets a state: a session nobody marked stays `null`. A session records its state only, not the values actually used in that session (Q206).

## Nutrition plan (M04 TG-h part 1)

Source: `backend/protocols/nutrition.py`, `backend/protocols/nutrition_views.py`. Owner-only: no route takes a user id or a row id, so each one reads and writes your own rows only; what you have not stored is `404`. Everything stored is what you declared. Nothing is filled in, nothing is seeded, and no food or nutrient record from an external database is stored (Q141, Q142, Q145). All these routes share one rate limit per user (scope `nutrition`, 60 per minute by default, `NUTRITION_THROTTLE_RATE`); above it the answer is `429` (Q454). A refused body is `400` with the reason under `detail`. The `/nutrition` page uses only these routes. There is no calendar entry and no export for these rows yet.

## `GET|PUT /api/protocols/nutrition/plan/`

`PUT {pattern, window_start, window_end, carbohydrate_percent, protein_percent, fat_percent}` stores your plan and replaces the previous one as a whole; `GET` returns it with `updated_at`, or `404` if you have none. `pattern` is required and is one of `omad`, `calorie_restriction`, `intermittent_fasting`, `conventional`. The eating window is optional: give both `window_start` and `window_end` as 24-hour times such as `"12:00"`, or neither. An end before the start is a window that crosses midnight; equal times are refused. The split is optional: give all three shares or none. A share is a percent of the whole, as a whole number or a decimal string with at most two decimals (`40`, `"33.34"`). A negative share is refused, and so are shares that do not add up to exactly 100. Any other key, such as a food or a calorie target, is refused. A part you leave out is stored empty (`null`). Only one plan is kept: earlier plans are not kept (Q453).

## `GET /api/protocols/nutrition/adherence/?from=<date>&to=<date>`

Lists every day of the range (at most 31 days) as `{from, to, days: [{date, state, note, state_set_at}]}`. A day you did not log has `state: null`: no state is ever guessed, and reading writes nothing.

## `GET|PUT|DELETE /api/protocols/nutrition/adherence/<date>/`

`PUT {state, note}` logs one day against your plan. `state` is `followed` or `deviated`. `note` is optional, at most 500 characters, and only goes with `deviated`: it says what the exception was. These two names are stored as they are and are not turned into `done`, `partial`, `skipped` or `missed` (Q451). Sending `PUT` again changes the day. Refused: a day before you have a plan, a day more than 366 days back, a day later than tomorrow (Q454). `GET` returns the day, or `404` if you did not log it. `DELETE` removes your entry, so the day has no state again.

## `GET /api/protocols/nutrition/tdee/`

Always answers `{value: null, unit: null, formula: null, activity_level, missing: [...]}`. No energy-expenditure (TDEE) number is given, because no formula with a cited source is stored (Q153). `missing` says what is absent, each entry with a `code` and a plain `message`: `formula_source` (always); `biological_profile` with `fields`, the empty ones among `date_of_birth`, `sex`, `ethnicity`, `height_cm`; `activity_level`, until you declare an exercise profile (below). Once you have one, `activity_level` leaves `missing` and the answer gives what you declared as words: `{strength, cardio, mobility, hiit}`, each `"yes"` or `"no"`; before that it is `null`. Your declaration is not turned into a scale, a factor or any number (Q477). The code holds no formula, no activity factor and no MET value (Q143, Q452).

## Exercise profile (M04 TG-j part 1)

Source: `backend/protocols/exercise.py`, `backend/protocols/exercise_views.py`. Owner-only: no route takes a user id or a row id, so each one reads and writes your own rows only; what you have not declared or planned is `404`. You say what you do and whether you did it. Sets, repetitions, loads, durations and intensities are not asked for and cannot be stored: a body with such a key is refused. No MET value is stored or shown (Q143). Nothing is filled in and nothing is seeded. All these routes share one rate limit per user (scope `exercise`, 60 per minute by default, `EXERCISE_THROTTLE_RATE`); above it the answer is `429` (Q478). A refused body is `400` with the reason under `detail`. The `/exercise` page uses only these routes. There is no calendar entry and no export for these rows yet, and VO2max is not part of this API yet.

## `GET|PUT /api/protocols/exercise/profile/`

`PUT {strength, cardio, mobility, hiit, strength_cadence, cardio_cadence, mobility_cadence, start_date}` stores your profile and replaces the previous one as a whole; `GET` returns it with `updated_at`, or `404` if you have none. `strength`, `cardio`, `mobility` and `hiit` are required and are `true` or `false`. A cadence is optional and says when you plan that activity. It is the same typed cadence as for intakes and therapy sessions: `{mode, times_per_day, days_of_week, interval_days}` with `mode` one of `daily`, `days_of_week`, `interval`. A cadence is refused for an activity you answered `false`. HIIT is a yes or no answer only and has no cadence (Q476). `start_date` is the day the cadences count from: it is required when you give a cadence and refused when you give none. Any other key is refused. A cadence you leave out is stored empty (`null`).

## `GET /api/protocols/exercise/sessions/?date=<date>`

Also `?from=<date>&to=<date>` for a range of at most 31 days. Lists the sessions your cadences make due, as `{from, to, sessions: [{date, kind, occurrence_index, state, note, state_set_at}]}`, ordered by date, then strength, cardio, mobility, then `occurrence_index`. `occurrence_index` counts the sessions of one kind on one day, from 1. A session you did not mark has `state: null`: no state is ever guessed, and reading writes nothing. A session you marked stays in the list even if you change the cadence later (Q479).

## `GET|PUT|DELETE /api/protocols/exercise/sessions/<date>/<kind>/<occurrence>/`

`PUT {state, note}` marks one due session. `state` is `done`, `partial`, `skipped` or `missed` (Q150). `note` is optional text of at most 500 characters. No other key is accepted. Sending `PUT` again changes the mark. `kind` is `strength`, `cardio` or `mobility`. A session that your profile does not make due, and that you never marked, is `404`. Refused with `400`: a day more than 366 days back, a day later than tomorrow (Q478). `GET` returns the session, marked or not. `DELETE` removes your mark, so the session has no state again; it is `404` if there is no mark.

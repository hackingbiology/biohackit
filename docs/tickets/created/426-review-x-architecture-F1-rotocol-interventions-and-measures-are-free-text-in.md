# [review] Protocol interventions and measures are free text in JSON, identified by position

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **critical**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: critical
- Evidence:
  - The four facets are JSON columns: `backend/protocols/models.py:91-94`. The module states
    "Names and units are kept as entered (no catalog or UCUM lookup until M03 TG-a/TG-b)":
    `backend/protocols/facets.py:2-3`. An intervention is `name`, `amount`, `unit`, `schedule` as
    text: `backend/protocols/facets.py:164-173`. A measure's `loinc_code` is only checked as text:
    `backend/protocols/facets.py:222`. Goals are plain strings: `backend/protocols/facets.py:231-232`.
  - TG-a and TG-b are done, but no task links an intervention to a `Substance`:
    `docs/QUESTIONS.md:318` (Q114, "until TG-a/TG-b link Substance rows"),
    `openspec/changes/m03-interventions-protocols/tasks.md:8-12`. A committed extraction attaches
    nothing: `backend/substances/extraction.py:149-161`.
  - The contract records the same: "Kept as entered, not a UCUM code":
    `openspec/contracts/m03/api.json:2101`, `:2169`.
  - Identity is the list position, in five places: intake events
    (`backend/protocols/models.py:216-217`), withheld items
    (`backend/protocols/publication.py:21-25`, carry-over check `:28-44`), change events ("lists
    compare by position", `backend/protocols/diffing.py:17-31`), label totals
    (`backend/protocols/ingredient_totals.py:34`), demo provenance, which needs a content hash to
    stay correct (`backend/demo/models.py:49-50`, `:87-96`).
  - Where position is not enough, identity is equality of all stored fields: the exposure start
    date walks back through versions with `item not in prior.snapshot[...]`
    (`backend/protocols/omop.py:43-70`), so a change of dose, formulation or schedule text restarts
    the exposure.
  - The only link to the catalog is an optional `product_id` number inside the JSON
    (`backend/protocols/facets.py:128-138`), which is owner-private and removed from the public
    view and from a fork (`backend/protocols/publication.py:18`, `:136-139`;
    `backend/protocols/forking.py:26-37`), and which no page can set
    (`frontend/src/lib/protocol-form.ts:25-26`).
  - The open questions already ask for this: `docs/QUESTIONS.md:411` (Q160, "Should interventions
    get a stored id instead?"), `:415` (Q162), `:681` (Q1448).
- Why it matters: every later module joins on "which substance, how much, in which unit, since
  when". The measurement planner derives the panel from the safety rules of active substances
  (`openspec/specs/measurement-planning/spec.md:9-15`) and words an overdue item against the
  responsible intervention and its duration (`:32-38`). Safety guardrails compare an entered dose
  with limits and warn on interactions (`openspec/specs/safety-guardrails/spec.md:32-45`).
  Inventory projects consumption per product. Cohorts and the calculated badge need to know that
  two people take the same thing (`openspec/specs/community-and-social/spec.md:26-31`, `:55-61`).
  None of this can be computed from text and a list index. The typing rule of
  `openspec/specs/data-standards-and-typing/spec.md:17-23` ("untyped/unresolved entries are marked
  ambiguous, never left as silent free text") is not met at the protocol boundary. Because versions
  are immutable and change events store positional paths such as `interventions[2].amount`
  forever, each new version adds history that will have to be migrated.
- Suggested fix: decide before M05. Give every intervention and measure a stable item id that is
  minted once and kept across versions and forks (a fork keeps the id of the item it copied).
  Add to an intervention a nullable `substance` reference (null means "ambiguous", with the
  review-queue entry the catalog already has), the amount as an exact decimal, a validated UCUM
  unit plus the unit as entered, and the name as entered. Validate `measures[].loinc_code` against
  the analyte registry and mark an unknown code as ambiguous. Re-key intake events, withheld
  items, demo provenance and the diff on the item id. Whether items stay in JSON or become rows
  matters less than the id and the references.

Source: docs/audit/2026-12-27/cross/architecture.md

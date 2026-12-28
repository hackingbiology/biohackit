# [review] Provenance and units are modelled in several incompatible ways

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F18` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - Provenance: a `Source` row with licence, URL and date (`backend/terminology/models.py:15-44`);
    a text plus a fetch date (`backend/substances/models.py:23-24`, `:50-51`); a text only
    (`backend/substances/models.py:84`, `:269`, `:295`); free text where blank means "not enforced"
    (`backend/protocols/models.py:291-292`); a text key inside JSON
    (`backend/protocols/facets.py:103-115`); a 200-character label
    (`backend/core/models.py:163`).
  - Units: a foreign key (`backend/core/models.py:63`); a code string plus an optional resolved
    key (`backend/core/models.py:306-314`); unvalidated strings of three different lengths
    (`backend/core/models.py:162`, `backend/protocols/models.py:234-235`, `:358-359`,
    `backend/substances/models.py:294`); free text (`backend/protocols/facets.py:171`).
  - Curated rows are corrected in place, with no history and no actor
    (`backend/substances/services.py:127-141`, `:162-184`); the reference tables carry no
    timestamps (`backend/terminology/models.py:15-21`).
- Why it matters: the roadmap asks for provenance on every value (`docs/ROADMAP.md:10-13`), and
  the research export admits only coded, provenanced values
  (`openspec/specs/analytics-and-open-data/spec.md:43-49`). With six shapes there is no single
  predicate "is this value coded and sourced?", and safety rules, interactions and evidence
  claims (M07, M08) will each need a citation type.
- Suggested fix: one citation model (the existing `Source`, moved to the shared reference app)
  for every sourced row; one UCUM value type (validated code, the text as entered kept beside
  it).

Source: docs/audit/2026-12-27/cross/architecture.md

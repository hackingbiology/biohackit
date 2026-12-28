# [review] Identifiers are local sequence numbers, also inside JSON

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F19` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: the row number is the public address of a protocol
  (`backend/protocols/public_urls.py:8`) and part of the default public name of a profile
  (`backend/accounts/serializers.py:55`). The API shows internal user ids as `actor`
  (`backend/protocols/views.py:93`, `:102`). Row ids are stored inside
  JSON, where no tool can remap them: `backend/protocols/facets.py:128-138`,
  `backend/substances/models.py:140`, `:218`. Fork lineage is two nullable keys that are cleared
  when the source is deleted (`backend/protocols/models.py:97-110`), so a group of forks loses its
  common origin when the original author erases the account. A synonym resolves only while its
  reviewer's account exists (`backend/substances/synonyms.py:32-33`; `docs/QUESTIONS.md:336`,
  Q123), so reviewed reference data stops resolving in a clone that does not contain that user.
- Why it matters: the snapshot must seed an independent instance, cohorts form around "the same
  protocol" across people, and agents and researchers need stable references.
- Suggested fix: an immutable public id on every user-facing entity, a lineage id copied onto
  forks, no row id inside JSON, a review that survives without the reviewer's row (date plus a
  stored label).

Source: docs/audit/2026-12-27/cross/architecture.md

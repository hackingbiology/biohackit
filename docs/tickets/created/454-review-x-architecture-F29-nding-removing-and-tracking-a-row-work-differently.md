# [review] Ending, removing and tracking a row work differently for every entity

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F29` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence:
  - No route removes or ends a protocol, not even a draft (`backend/protocols/urls.py:28-36`); a
    therapy and a therapy type have no update, end or delete (`backend/protocols/urls.py:7-9`,
    `backend/protocols/therapy_views.py:131-133`); a product cannot be removed
    (`backend/substances/product_views.py:74-82`); a typed lab report cannot be removed, an
    imported one can (`backend/core/views.py:353-357`).
  - Two of these have a cap, so the cap is final: 50 therapies and 100 therapy types per user
    (`backend/protocols/therapy.py:48-49`, `:129`, `:177`). By reading, a user who reaches it can
    neither add nor remove one.
  - Change tracking: a lab result has no timestamp of its own (`backend/core/models.py:293-334`);
    most rows have a creation time only (`backend/protocols/models.py:95`,
    `backend/substances/models.py:25`); nothing records that a row was withdrawn. The only removal
    list in the code is for demo data (`backend/demo/load.py:89`).
- Why it matters: inventory lots end, studies stop, a manager is revoked, an item is withheld
  after it was public. The open-data snapshot must leave out what was withdrawn and a clone
  should be able to learn it (`openspec/specs/analytics-and-open-data/spec.md:25-27`). Each of
  M05-M12 will otherwise invent its own rule.
- Suggested fix: one lifecycle convention in a shared base model: creation and update times on
  every row, an end date for plans, deletion for rows that were never active or public, and a
  tombstone (id and time) for anything that was public.

Source: docs/audit/2026-12-27/cross/architecture.md

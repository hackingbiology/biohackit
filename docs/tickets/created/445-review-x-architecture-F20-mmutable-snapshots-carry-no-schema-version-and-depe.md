# [review] Immutable snapshots carry no schema version and depend on mutable rows

Labels: review
Parent: #401

Part of #401

Finding `x-architecture-F20` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: a snapshot is the tracked fields as they are (`backend/protocols/services.py:46-47`,
  `:138-145`), read by direct key access (`backend/protocols/diffing.py:34-56`,
  `backend/protocols/daily_schedule.py:36-44`); nothing marks its shape, and the model refuses
  updates (`backend/protocols/models.py:15-47`). A version references a product whose label can
  be edited and whose ingredients can be changed or removed later
  (`backend/substances/product_views.py:78-104`), and the totals are computed "as it stands now"
  (`backend/protocols/views.py:177-187`); an intervention whose product is not found is skipped
  without a note (`backend/protocols/ingredient_totals.py:57-59`).
  Publication events are appended to an existing version (`backend/protocols/publication.py:59-74`).
- Why it matters: F1 changes the item shape. Old snapshots then need either a rewrite, which the
  immutability rule forbids, or readers that know the old shape.
- Suggested fix: a `schema_version` in every snapshot and one reader that upgrades old shapes in
  memory; copy the label facts a version relied on into the snapshot.

Source: docs/audit/2026-12-27/cross/architecture.md

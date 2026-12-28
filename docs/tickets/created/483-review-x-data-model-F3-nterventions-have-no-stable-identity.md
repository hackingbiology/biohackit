# [review] Interventions have no stable identity

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/protocols/models.py:216-217` (`intervention_key` is the position in the snapshot, as text); `backend/protocols/intake_export.py:25-26` and `backend/protocols/daily_schedule.py:36`; `backend/protocols/publication.py:28-44` (withheld items are positional keys, carried over only when the item is unchanged at the same position); `backend/demo/models.py:31-33,49-50` (position plus a content hash); `backend/protocols/omop.py:43-66` (an exposure continues only while the whole item is equal); `docs/QUESTIONS.md:411` (Q160: "Should interventions get a stored id instead?").
- Why it matters: four mechanisms work around the missing id, each with its own rule. Any edit of any key (adding a route, linking a product, fixing a typo in the schedule) makes the item "new": the OMOP start date moves to the edit, intake events of the earlier version cannot be joined to the later one, and adherence for one substance is split across versions. Two identical items in one protocol cannot be told apart. The daily schedule lists every stored event of the day (`backend/protocols/daily_schedule.py:73`); nothing marks the pending events of a superseded version. The change log has the same weakness: lists are compared by position (`backend/protocols/diffing.py:17-30`, used at `backend/protocols/services.py:130`), so inserting or removing one item in the middle is recorded as a change of every item after it, and the stored events no longer say what the person actually changed.
- Suggested fix: give each intervention a UUID when it is created, keep it across versions and copy an "origin id" into forks. Key `IntakeEvent`, withheld items and demo provenance by it. Define exposure continuity on that id plus the dose fields only.

Source: docs/audit/2026-12-27/cross/data-model.md

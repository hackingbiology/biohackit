# [review] A protocol version has no effective date

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F4` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/protocols/models.py:116-126` (`ProtocolVersion` has `created_at` only); `backend/protocols/services.py:133,142` (`created_at` is the server time of the save); `backend/protocols/omop.py:65-70` (that timestamp becomes `drug_exposure_start_date`); `docs/omop/drug-exposure-mapping.md:16`; `openspec/specs/protocols/spec.md:25-30,63-66`.
- Why it matters: the model stores when a change was recorded, not when it took effect. A dose changed on Friday and typed in on Monday is dated Monday. The spec invites backfilling "prior changes as history" for someone already on a protocol; that cannot be represented, because every version is dated now. "Measurements bind to the version in effect" then binds results to the wrong version whenever recording is late, which is the normal case. Only version 1 has an escape (`in_effect_since`). The M05 draft of the same day turns this into a requirement ("Each later version SHALL be in effect from the day it was created", `docs/drafts/2026-12-27/m05-daily-log-measurement-planning/specs/measurement-planning/spec.md:148`), so the daily log, the planner and the binding of measurements would all inherit it.
- Suggested fix: add `effective_from` (date) to `ProtocolVersion`, default the creation date, settable to an earlier date with the mandatory reason, never later than `created_at`. Use it for exposure dates and for binding measurements. Mark backfilled versions with the existing `history` value.

Source: docs/audit/2026-12-27/cross/data-model.md

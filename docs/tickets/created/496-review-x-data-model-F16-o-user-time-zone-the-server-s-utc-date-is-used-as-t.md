# [review] No user time zone; the server's UTC date is used as "today"

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F16` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence: `backend/accounts/models.py:64-80` (no time-zone field); `backend/protocols/services.py:314,324` (`tracked_since` and "not in the future" use the server date); `backend/substances/services.py:53-54`; `backend/protocols/nutrition.py:44-47,133` (a one-day allowance added as a workaround); `backend/protocols/models.py:485-487` (eating window as local wall-clock time with no zone); `backend/biohackit/settings.py:280`.
- Why it matters: for a user east of UTC, today's date is "in the future" during their morning, so importing a protocol in effect since today or a label fetched today is refused, while adherence is accepted because of the workaround. Due dates, adherence days and windows have no defined zone, which also blocks reminders and daylight-saving handling. The M05 draft of the same day raises the question without answering it (`docs/drafts/2026-12-27/m05-daily-log-measurement-planning/QUESTIONS.md:47`).
- Suggested fix: add an IANA time zone to `Profile` and one helper for "the user's today"; use it in every date check.

Source: docs/audit/2026-12-27/cross/data-model.md

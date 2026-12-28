# [review] No item-level erasure or rectification for most record types

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium.

**Evidence**
- A lab report typed by hand cannot be deleted: only an import can be rolled back, anything else is a 409 (`backend/core/views.py:351-362`).
- A single result cannot be deleted or corrected. It can be marked `retracted`, which is "kept for audit" and "cannot be restored" (`backend/core/views.py:583-620`; `docs/QUESTIONS.md:233`; `frontend/src/lib/i18n.ts:968`).
- A protocol has no delete route in any state, draft included (`backend/protocols/views.py:140-156`; `backend/protocols/urls.py:28-36`). Versions and change events, with their free-text reasons, are immutable (`backend/protocols/models.py:15-47`).
- No delete route for a therapy, a therapy type, a product (only its ingredients), the nutrition plan, the exercise profile or a staged extraction (`backend/protocols/therapy_views.py:87-176`; `backend/substances/product_views.py:62-104`; `backend/protocols/nutrition_views.py:64-75`; `backend/protocols/exercise_views.py:37-48`; Q124, `docs/QUESTIONS.md:338`).
- Deletion does exist for a nutrition day and an exercise session mark (`backend/protocols/nutrition_views.py:104-107`; `backend/protocols/exercise_views.py:82`).
- So the only way to remove one mistyped manual lab report, or a draft protocol created by mistake, is to erase the whole account.

**Why it matters**
GDPR Art. 16 and Art. 17 apply to single records as well as to accounts. Immutable history is a good scientific rule for *published* or *aggregated* data; for a private record that the owner says is wrong, "kept for audit" needs a stated purpose and a stated period, or it is just retention.

**Suggested fix**
1. Allow the owner to delete their own manual report, a single result, a draft protocol, a never-published protocol, a therapy and a product.
2. For published protocols: unpublish, then delete; forks keep their copy, as the unpublish text already says (`frontend/src/lib/i18n.ts:1797`).
3. Where history must stay for the integrity of statistics, keep a tombstone without the value, and say so in the interface with the period.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md

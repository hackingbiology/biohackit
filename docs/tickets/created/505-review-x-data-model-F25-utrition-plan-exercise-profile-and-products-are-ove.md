# [review] Nutrition plan, exercise profile and products are overwritten while other records refer to them

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F25` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: medium
- Evidence: `backend/protocols/nutrition.py:98-125` ("replacing the previous one as a whole") and `backend/protocols/models.py:474-498,552-565` (an adherence day names no plan); `backend/protocols/exercise.py:63-84` and `backend/protocols/models.py:603-623,648-663`; `backend/substances/products.py:71-84,123-136` (a product's label and ingredient amounts can be changed) while immutable versions point to it by `product_id` (`backend/protocols/facets.py:128-150`); `openspec/project.md:28` ("every change is versioned and tracked").
- Why it matters: "followed" on a given day means "followed the plan as it was that day". After the plan is edited, that plan no longer exists anywhere, so adherence cannot be interpreted and cannot qualify an N-of-1 result. In the same way a past protocol version cannot be read as it was once its product's composition has been edited.
- Suggested fix: keep plan and profile as append-only rows with `valid_from`, and link each adherence or session row to the row in force. Version products, or copy the label composition into the protocol version when it is created.

Source: docs/audit/2026-12-27/cross/data-model.md

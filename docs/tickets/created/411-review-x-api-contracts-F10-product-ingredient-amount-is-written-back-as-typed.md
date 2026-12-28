# [review] A product ingredient amount is written back as typed but read back with twelve decimals

Labels: review
Parent: #401

Part of #401

Finding `x-api-contracts-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: **low** (by reading)
- Evidence: `backend/substances/product_views.py:20-28` formats the in-memory value after a create
  or an edit (`"500"`, asserted at `backend/tests/test_contract_m03.py:1215`), while a later read
  loads the column `backend/substances/models.py:291-293` (twelve decimal places), which Django
  returns quantised, so the same field reads `"500.000000000000"`. No test reads a non-null amount
  back through `GET` (`backend/tests/test_contract_m03.py:1132-1135` uses a null amount). The
  nutrition view avoids exactly this with `plan.refresh_from_db()`
  (`backend/protocols/nutrition_views.py:74`).
- Why it matters: the page shows the text as received (`frontend/src/app/products/ProductCard.tsx:127`)
  and pre-fills the edit form with it (`frontend/src/app/products/IngredientForm.tsx:41`), so a label
  amount changes its look after a reload; the contract text (`openspec/contracts/m03/api.json:1791`)
  describes one form only.
- Suggested fix: choose one text form (the normalised one of `backend/protocols/therapy.py:200`
  keeps what the label says), apply it in `ingredient_data`, state it in the contract and add a
  read-back assertion. The same sentence of the nutrition contract is also inexact:
  `openspec/contracts/m04/api.json:2141` says "such as 40", the API answers `"40.00"`
  (`backend/tests/test_nutrition_plan.py:149-150`).

Source: docs/audit/2026-12-27/cross/api-contracts.md

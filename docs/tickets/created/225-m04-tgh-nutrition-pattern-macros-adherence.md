# [M04] TG-h part 1: declared nutrition plan, day log and a TDEE read with no number
Labels: autodev, feature
Milestone: unknown (Q208)
Parent: unknown (Q208)

Goal: a user records the eating pattern they intend to follow (OMAD, calorie restriction, intermittent fasting or conventional), its eating window and a carbohydrate / protein / fat split, and logs each day as followed or deviated, with a note for a deviation. Every value is the user's own declaration: nothing is filled in, nothing is seeded and no food record is stored (Q141, Q142, Q145). The TDEE read gives no number and names what is missing, because no formula with a cited source is stored (Q153, Q143). No new dependency; one migration (`protocols` 0009).

Spec refs: openspec/specs/nutrition-management/spec.md "Declare the typical eating schedule/pattern", "Typical macronutrient composition", "Log adherence to the nutrition plan"; openspec/changes/m04-pills-therapeutics-nutrition-exercise nutrition delta "Compute TDEE" (modified), "No food composition data is stored without settled terms" (TG-h).

Acceptance: `backend/.venv/bin/pytest backend/tests -k nutrition` passes with a test for each of `nutrition-management::no-source-no-number`, `::macro-split-recorded`, `::fasting-exception-logged`, `::no-food-record-is-stored`; shares that are negative or do not add up to 100 are refused by the API and by the database; a day with no row has state `null`; a second user gets `404` on the plan and the day; the TDEE read holds no number in any test; migration 0009 has no data operation; `backend/pyproject.toml` and `uv.lock` unchanged.

Not in this group: the TDEE computation (waits on Q153 and on the activity level of TG-j), the calendar and meal-timed intakes (M05), food data (TG-i), any screen. `nutrition-management::fasting-pattern-declared-and-scheduled` and `::tdee-from-profile-and-activity` have no tagged test. Open choices: Q451–Q455.

# [M04] TG-h part 2: nutrition plan, adherence and TDEE-missing page

Labels: autodev, feature
Milestone: unknown (Q208)
Parent: unknown

Goal: a static `/nutrition` page where a signed-in user declares their eating pattern, window and macro split, logs each day as followed or deviated with a note, and sees the TDEE read as "no number yet" with what is missing, on the existing `/api/protocols/nutrition/` endpoints only. Also fixes the residual review finding on `/settings` (no false "not set yet" while loading or after a failed read).

Spec: M04 nutrition "Declare the typical eating schedule/pattern", "Typical macronutrient composition", "Log adherence to the nutrition plan", "Compute TDEE" (modified); scenarios `nutrition-management::macro-split-recorded`, `::fasting-exception-logged`, `::no-source-no-number`.

Acceptance: tests in frontend/src/__tests__/nutrition.test.tsx and settings.test.tsx; no TDEE number, calorie value or food item rendered; no backend change, no new dependency; mobile gate route added; gates green.

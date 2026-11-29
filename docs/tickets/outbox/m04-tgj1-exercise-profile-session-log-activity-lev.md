# [M04] TG-j part 1: declared exercise profile, session log and the declared activity level
Labels: autodev, feature
Milestone: unknown (Q208)
Parent: unknown (Q208)

Goal: a user declares strength, cardio, mobility and whether HIIT is performed, gives each planned activity a typed cadence, and marks each due session as done, partial, skipped or missed, with an optional note. No sets, repetitions or loads are asked for or stored. The TDEE read gives the declared answers as words and stops listing the activity level as missing once a profile exists; it still gives no number (Q153). No MET value, activity factor or activity-level scale is stored or shown (Q143, Q477). No new dependency; one migration (`protocols` 0010), nothing seeded.

Spec refs: openspec/specs/exercise-reporting/spec.md "Define the exercise activity profile", "Log done or not-done"; openspec/changes/m04-pills-therapeutics-nutrition-exercise exercise delta "Activity level is declared, with no MET table" (TG-j).

Acceptance: `backend/.venv/bin/pytest backend/tests/test_exercise_profile.py backend/tests/test_nutrition_plan.py` passes with a test for each of `exercise-reporting::activity-declared-not-micro-managed`, `::weekly-strength-session-logged`, `::activity-level-without-met-values`; a body with `sets` or `reps` is refused and nothing is stored; a second user gets `404` on the profile and on a session; the TDEE read with a profile holds no number; migration 0010 has no data operation; `backend/pyproject.toml` and `uv.lock` unchanged.

Not in this group: calendar placement next to pill intakes and therapy sessions and in-app reminders (`exercise-reporting::exercise-on-the-weekly-plan`), VO2max (`::vo2max-recorded`, `::vo2max-has-no-invented-code`, Q149), any screen. Open choices: Q476–Q479.

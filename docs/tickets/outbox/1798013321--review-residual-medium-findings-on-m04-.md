# [review] Residual medium findings on m04-tgh2-nutrition-plan-adherence-page

Labels: autodev

[
 {
  "file": "frontend/src/app/nutrition/AdherencePanel.tsx",
  "line": 204,
  "severity": "medium",
  "claim": "Followed/deviated buttons stay enabled while the day read is still loading, so a late read can overwrite a just-saved day with 'No entry' and clear the note.",
  "fix": "Disable mark/clear while entry === 'loading', or use a request counter or AbortController so a save or clear outranks any read still running. Add a test where the day GET resolves after the PUT.",
  "confirmed": true,
  "reason": "Lines 204, 207 and 213 disable the buttons only on `busy || !day`, not on `entry === 'loading'`. The read effect's `live` flag (lines 73-89) is cleared only when `day` changes, and the date input is disabled while busy (line 166). A read already in flight therefore stays live and can call setEntry and setNote(\"\") after mark() has stored the saved state. I read the code only and did not run the race."
 },
 {
  "file": "frontend/src/lib/nutrition.ts",
  "line": 76,
  "severity": "medium",
  "claim": "The plan form shows the backend's raw refusal text, which includes snake_case field keys and enum codes, instead of plain words.",
  "fix": "Map the known refusals (no pattern chosen, partial split, negative share, window start or end missing) to plain EN strings in i18n.ts using the labels the user sees. Keep the raw text only as a fallback. Add a test for each case.",
  "confirmed": true,
  "reason": "refusalOf (lines 72-76) returns the message unchanged, or prefixed with the field key. The backend raises 'pattern must be one of omad, calorie_restriction, ...' (nutrition.py:109), 'give all of carbohydrate_percent, ..., or none' (:88) and '{field} must not be negative' (:77). The only refusal test (nutrition.test.tsx:132-141) uses the sum-not-100 message, so these cases are untested. The task says the refusal must appear in plain words, so the snake_case keys and enum codes fall short of it."
 }
]

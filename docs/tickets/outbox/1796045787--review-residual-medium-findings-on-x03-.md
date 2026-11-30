# [review] Residual medium findings on x03-e1b-today-page-bottom-nav

Labels: autodev

[
 {
  "file": "frontend/src/app/today/page.tsx",
  "line": 49,
  "severity": "medium",
  "claim": "The Done button stays active while its request is in flight, so a double tap sends two requests to the same mark_url.",
  "fix": "Keep a pending set or url in state. Set it before `await markDone` and clear it in `finally`. Treat pending or done as disabled, with no onClick and aria-disabled. Add a test where the mark fetch stays unresolved, tap twice, and assert one non-GET call.",
  "confirmed": true,
  "reason": "page.tsx:86-96 `done()` has no in-flight guard. `isDone` only becomes true after `await markDone` resolves and `setItems` runs. The onClick on line 49 stays active until then, so two quick taps send two requests."
 },
 {
  "file": "frontend/src/lib/today.ts",
  "line": 74,
  "severity": "medium",
  "claim": "Tapping Done on an item that already has a partial, skipped or missed state sends only {state}, which erases the stored exercise-session note or the intake's entered amount and unit.",
  "fix": "Offer one-tap Done only when item.state is null, and disable or hide it for any other state. Alternatively, resend the existing note or amount unchanged. Add a test for an item with state 'partial'.",
  "confirmed": true,
  "reason": "today.ts:74 sends only {state:'done'}. backend/protocols/exercise.py:180-181 and 197-210 turn a missing note into \"\" and write it through update_or_create. backend/protocols/intake.py:65-68 and 99-104 turn a missing amount into (None, \"\") and overwrite entered_amount and entered_unit. page.tsx:36 disables the button only when the state is already 'done', so partial, skipped and missed items keep an active button and lose their data on one tap."
 },
 {
  "file": "frontend/src/app/today/page.tsx",
  "line": 39,
  "severity": "medium",
  "claim": "Exercise sessions show the raw backend enum key (strength, cardio, mobility) as their name, untranslated and outside i18n.",
  "fix": "Add an exerciseKinds map to TodayStrings in i18n.ts. For exercise_session items, render `t.exerciseKinds[item.name] ?? item.name` in both the visible name and the aria-label.",
  "confirmed": true,
  "reason": "backend/protocols/today.py:62 sets name to row['kind'], the raw ExerciseKind value. page.tsx:39 and 47 print item.name directly, so the lowercase key shows on screen and in the button's aria-label, with no i18n lookup."
 }
]

# [M04] TG-j part 2: /exercise page for the activity profile and session log

Labels: autodev, feature
Milestone: unknown
Parent: unknown

Goal: a static /exercise page where a signed-in user declares their activity profile (strength, cardio, mobility, HIIT yes/no, optional schedule and start date) and marks each session of a day as done, partial, skipped or missed with an optional note, on the existing /api/protocols/exercise/ endpoints only. No sets, load, duration, intensity or MET field. Also fixes review ticket 1798013321 on /nutrition.

Spec refs: exercise-reporting::activity-declared-not-micro-managed, ::weekly-strength-session-logged, ::activity-level-without-met-values.

Milestone and parent follow the default of Q208 (no M04 milestone title or parent issue is recorded in this repo).

Acceptance: frontend tests, lint, type-check, static export and mobile gate pass; no backend change.

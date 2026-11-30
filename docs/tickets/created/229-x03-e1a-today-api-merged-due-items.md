# [X03] e1a: the Today API
Labels: autodev, feature
Milestone: unknown
Parent: unknown

Goal: one read for everything due on a date, and one POST to mark an intake.
Spec refs: x03-mobile-experience, scenario mobile-experience::due-items-are-listed-and-marked-in-one-tap.
Acceptance: GET /api/daily-log/today/?date= lists intakes, therapy sessions and exercise sessions of the signed-in user only; POST /api/daily-log/intakes/<id>/state/ sets one intake; bad input is 400/404. Measurements wait for M05.

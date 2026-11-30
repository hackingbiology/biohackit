# [X03] e1 part 2: the Today page and bottom navigation
Labels: autodev, feature
Milestone: unknown
Parent: unknown

Goal: a signed-in user opens /today, sees every due intake, therapy session and exercise session with name, time (or "No set time") and state, and marks one done with one tap. A bottom navigation on every page links to Today.

Spec refs: x03-mobile-experience, scenarios `mobile-experience::due-items-are-listed-and-marked-in-one-tap` and `mobile-experience::today-is-reachable-in-two-taps` (task e1b).

Acceptance: `pnpm --dir frontend test`, lint and build pass; mobile gate passes with /today and an empty allowlist; no backend change; no new dependency. Planned measurements wait for M05.

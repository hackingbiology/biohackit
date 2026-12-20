# autodev: Fable burn until 22:50 on Sunday 20 Dec

Labels: autodev

**What:** burn mode for autodev from about 19:00 until 22:50 Rome time on 20 Dec 2026. All roles run on Fable (claude-fable-5-2), with 4–6 code lanes and 2 analysis lanes, and no account stop before 100%.

**Why:** Fabio, 20 Dec 2026: Fable has unused allowance before the weekly reset (23:00 Rome), so use all of it on biohack.it, with as many agents as possible. This is an explicit exception to the 17 Dec consumption pause.

**Plan**
- [x] CFG: burn_until 2026-12-20T21:50Z, burn_target_pct 100, burn_stop_pct 100
- [x] scale.json: lanes 4–6, gate_slots 4, analysis_lanes 2 (8 CPUs shared with other projects)
- [ ] restart autodev
- [ ] after 22:50: back to normal models, 1 lane, analysis_lanes 0, 40% cap; remove burn_start.json

**Done when** the burn has run until 22:50 and autodev is back to normal settings.

# autodev: temporary lower weekly cap (20% until 20 Dec)

Labels: autodev

**What:** a temporary weekly share cap for autodev, set in tools/autodev2/state/scale.json (`weekly_share_pct` + `share_until`). It returns to the 40% cap by itself at the expiry, with no restart.

**Why:** Fabio, 15 Dec 2026: other projects need the shared weekly allowance this week, so biohack.it slows to half (40% → 20%) until the weekly reset (Sun 20 Dec, 23:00 Rome). This week's share is already about 19%, so autodev stays mostly paused until Monday.

**Plan**
- [x] `weekly_cap()` in orchestrator.py reads the override from scale.json, with an expiry
- [x] scale.json: weekly_share_pct 20 until 2026-12-20T22:00Z (scale.json is runtime state, not committed)
- [ ] restart autodev after the running task merges
- [ ] Monday 21 Dec: check the cap is back to 40%

**Done when** the cap is 20% this week and 40% again from Monday 21 Dec.

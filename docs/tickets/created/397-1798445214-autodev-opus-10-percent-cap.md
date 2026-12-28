# autodev: resume on Opus with a 10% weekly cap

Labels: autodev

**What:** autodev restarts after the 27 Dec stop with all roles on Opus (planner, implementer, reviewer, verifier) and a weekly share cap of 10% (scale.json override, no expiry until Fabio changes it), one lane.

**Why:** Fabio, 28 Dec 2026: go back to work with Opus at 10% of the weekly tokens, after the 27 Dec Fable run used the allowance of the week.

**Plan**
- [x] CFG models: all roles opus
- [x] scale.json: weekly_share_pct 10, share_until 2027-12-31
- [x] restart the service
- [ ] next digest: check the cap line shows 10%

**Done when** autodev runs on Opus and pauses at 10% of the weekly limit.

# [X05] a3c part 1: therapy records from whole lines

Labels: autodev, feature
Milestone: X05 Product walkthrough
Parent:

Goal: lines in a post that state a therapy (`<known substance> [:=]? <number> <UCUM mass unit> <closed-list frequency>`) become demo therapy records with pseudonym, post URL, post date and snapshot hash; anything else is dropped with a reason. Distributions are left to a3c2.

Spec refs: x05-product-walkthrough, requirement "Therapy lines are extracted with precision over recall" (therapy-line-accepted, therapy-line-any-other-content-dropped, ambiguous-or-unknown-substance-dropped).

Acceptance:
- `backend/.venv/bin/pytest backend/demo -q` passes on SQLite.
- The trace matrix lists the new scenarios as covered.
- No new dependency, no migration; `gates.sh` passes.

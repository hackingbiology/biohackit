# [MVP1] AI chat c1 part 2a: confirm the lab results of a draft, and undo it

Labels: autodev, feature
Milestone: unknown (no MVP1 milestone title is recorded in this repository)
Parent: #716

Goal: the person checks what their own AI read from a lab report, moves only the right results into their record, and can change their mind for 24 hours.

Spec: `openspec/changes/mvp1-first-release/specs/agent-access/spec.md` and `design-drafts.md`, section 7. Contract: `openspec/contracts/drafts/api.json`.

- [x] Confirm all or some results; one transaction, owner only, with the version that was read
- [x] Lines that cannot be stored are named with a code; nothing is converted or guessed
- [x] Results already in the record are asked about
- [x] Undo within 24 hours, only of what that confirmation created
- [ ] Products, intakes and profile: task 4.2b2, after c1b
- [ ] The page "Check and confirm" and the demo draft: c2

Done when: the six new scenarios of `agent-access` have a test and all gates pass.

AI entry: not affected.

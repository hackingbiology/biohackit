# [MVP1] AI chat c1 part 1: drafts kept apart, checked and matched

Labels: autodev, feature
Milestone: unknown (no MVP1 milestone title is recorded in this repository)
Parent: #716

Goal: what a person's own AI prepares waits in a safe place, apart from the record, until the person confirms it.

Spec: `openspec/changes/mvp1-first-release/specs/agent-access/spec.md` and `design-drafts.md`. Contract: `openspec/contracts/drafts/api.json`.

- [x] Create, list, read, correct a line, discard; expiry after 7 days
- [x] Strict parser of `biohackit-draft/1`; exact matching; warning codes, never guesses
- [x] At most 20 drafts a person and 500 lines a draft (Q3197, Q3198)
- [ ] Part 2, its own task: confirm into the record, duplicates, 24-hour undo

Done when: the eight new scenarios of `agent-access` have a test, no draft changes the record, and all gates pass.

AI entry: the format in `skills/biohackit/SKILL.md` is unchanged; a test parses its example.

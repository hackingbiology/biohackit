# [review] The pipeline can only create issues; a task's own ticket appears after the work is merged and nothing closes it

Labels: review
Parent: #401

Part of #401

Finding `c000-F6` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: gap · Severity: medium
- Evidence: `.github/workflows/tickets.yml:34` (the only `gh` call); `tools/autodev2/prompts/implementer.md:13` and `:15` (the ticket file is written in the task branch and the commit says `Refs #N`); `tools/autodev2/prompts/planner.md:25` (`"refs": "Refs #4"`, the parent issue); `tools/autodev/PROMPT.md:23-24` (the number exists only after the Action ran). Example: `docs/tickets/outbox/x04-d3-optional-services-not-configured.md` waits in the outbox of the same tree in which `openspec/changes/x04-self-contained-runtime/tasks.md:25` already marks d3 as done: the ticket was pushed together with the finished work.
- Why it matters: the commit that does the work cannot name its ticket, because the number does not exist yet. The issue is opened for work that is already merged, stays open, and receives no checkbox update, comment or outcome. A reader of the tracker cannot tell finished work from pending work. (The state of the issues on GitHub was not checked.)
- Suggested fix: let an outbox file carry the outcome (`State: closed`, the commit, a closing comment) so the workflow creates and closes in one run; or add an `updates/` folder whose files become comments or closures of an existing issue; or file the ticket in a separate push when the task is planned, so the final commit can say `Closes #n`.

Source: docs/audit/2026-12-27/files/c000.md

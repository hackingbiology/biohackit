# [review] Ticket workflow: a failed push is silent and can create duplicate issues

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F21` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Low

**Evidence**

- `.github/workflows/tickets.yml:41`: the retry loop ends with `sleep 5`, whose status is 0. Three failed pushes leave the step green. The issues exist, the files stay in the outbox, and the next run creates them again.
- Under the default `bash -e` of a `run:` step (not re-verified), a ticket whose two `gh issue create` attempts fail (`:34`) stops the step. Files that became issues earlier in the same run are not moved, and are created again.
- A run checks out the commit that started it. When two pushes arrive close together, the second run still sees the outbox file of the first and creates it again. The `concurrency: tickets` group (`:12`) only puts the runs in a queue.
- `:34` falls back to an issue without labels and milestone when the first attempt fails, for example on an unknown milestone, and does not say so.
- Local observation: `docs/tickets/outbox/x04-d3-optional-services-not-configured.md` was still in the outbox at the last sync, 43 minutes after its push. Whether its run failed was not checked.

**Why it matters**

- The ticket trail is a stated requirement of the process (`tools/autodev/PROMPT.md:18`). Lost or duplicate tickets make it unreliable.

**Suggested fix**

1. Start the script with `set -euo pipefail`.
2. Handle one file at a time and commit and push after each.
3. Fail the step when the push fails.
4. Check out `main` at run time, not the commit that started the run.
5. Look for an open issue with the same title before creating one, and report dropped labels.

Source: docs/audit/2026-12-27/cross/ci-gates.md

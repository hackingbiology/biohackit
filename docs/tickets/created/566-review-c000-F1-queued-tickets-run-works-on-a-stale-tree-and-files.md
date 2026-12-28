# [review] A queued tickets run works on a stale tree and files the same ticket twice

Labels: review
Parent: #401

Part of #401

Finding `c000-F1` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: bug (concurrency) · Severity: high
- Evidence: `.github/workflows/tickets.yml:17` (checkout without `ref`: the commit of the push event, not the head of main); `:12` (runs are queued, not refreshed); `:22` (the whole outbox of that commit is processed); `:36-41`. The sequence that triggers it: `tools/autodev2/orchestrator.py:359-361` (merge push, which carries the task's own ticket file) followed seconds later by `:505-506` and `:518-522` (review ticket: commit and push).
- Failure scenario: push A adds `outbox/a.md`; push B, seconds later, adds `outbox/b.md`. Run A creates issue n for `a.md`, moves it, rebases over B and pushes. Run B was waiting in the same concurrency group; it checks out commit B, where `a.md` is still in the outbox. It creates issue n+1 for `a.md` again and n+2 for `b.md`, moves both and commits. Its `git pull --rebase` stops: the same file was moved to `created/n-a.md` on main and to `created/n+1-a.md` locally. Nothing is pushed and the run is green (F2). `b.md` is still in the outbox on main, so the next run files it once more as n+3.
- Evidence in the repository that this happens:
  - `docs/tickets/created/` holds 270 files numbered 18 to 394; 107 numbers in that range have no file. They form 47 gaps of exactly two or three consecutive numbers, never one.
  - 45 of the 47 gaps are immediately followed by a "[review] Residual medium findings" ticket, the one the orchestrator pushes seconds after a merge, and 44 of those are immediately preceded by the ticket of a task (the file that came with the merge push). The other two gaps are followed by a digest.
  - Latest case: `390-x01-getbased-import-review-page.md`, no file for 391 and 392, then `393-1798354768--review-residual-medium-findings-on-x01-.md` and `394-digest-2026-12-27.md`. The review ticket's name carries its creation time (epoch 1798354768 = 2026-12-27 06:59:28 UTC), yet it received a number only with the digest push hours later. The commit subjects given to this review session show the same order: review ticket, "tickets: created issues from outbox", digest, "tickets: created issues from outbox".
  - No gap precedes a "[review] Blocking findings left" ticket (`263-…`, `264-…`, `266-…`, `267-…`): those are filed when the task is not merged, so no merge push comes just before. No gap precedes a residual-findings ticket whose task added no ticket file of its own (`299-…`, `350-…`), and there is none in the stretch without review tickets (304 to 328).
- Why it matters: if the model holds, about 107 surplus issues exist on GitHub, and every task that merges with residual findings adds two or three. The project's rule of one ticket per piece of work, and anything that counts or links issues (`tools/telegram/collect.py:51-55`), is undermined. Whether issues 391 and 392 are copies of 390 and 393 was not checked (no network access).
- Suggested fix: check out the head of the branch (`with: { ref: main }`) so each queued run sees the moves of the previous one; make filing idempotent (put a marker such as `<!-- outbox: <file name> -->` in the body and search for it before creating); fix F2 so a failed push is visible. Then close the surplus issues as duplicates.

Source: docs/audit/2026-12-27/files/c000.md

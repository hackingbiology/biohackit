# [review] The final push can fail and the run still ends green

Labels: review
Parent: #401

Part of #401

Finding `c000-F2` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

- Kind: robustness (error handling hides a failure) · Severity: high
- Evidence: `.github/workflows/tickets.yml:41`; `:34-35` (the URL of each new issue is captured and never printed).
- Reason: in `for i in 1 2 3; do git pull -q --rebase origin main && git push && break; sleep 5; done` a failed attempt ends with `sleep 5`, whose status is 0; after three failures the step succeeds. After a rebase conflict there is no `git rebase --abort`, so attempts two and three cannot succeed either.
- Failure scenario: any reason the push fails (the conflict of F1, a protected branch, a network error). The issues exist on GitHub, the files stay in the outbox, the run is green, and the next run files all of them again. The log does not say which issue was created for which file, so the cleanup has to be done by reading the tracker.
- Suggested fix: remember whether a push succeeded and `exit 1` otherwise; abort a failed rebase before retrying; print `file -> issue URL` for every ticket to the log and to `$GITHUB_STEP_SUMMARY`. After F1 and F2 are fixed, a daily `schedule` trigger is a cheap way to pick up leftovers.

Source: docs/audit/2026-12-27/files/c000.md

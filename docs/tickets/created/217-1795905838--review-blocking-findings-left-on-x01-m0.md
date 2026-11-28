# [review] Blocking findings left on x01-m05-ecosystem-scan-daily-log-measurement-p-6

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 431,
  "severity": "high",
  "claim": "The new questions Q173, Q174 and Q175 collide with three different questions already on origin/main, so the acceptance criterion \"new question numbers are unique on origin/main\" fails.",
  "fix": "Run `git fetch origin`, rebase onto origin/main, and renumber the nine new questions from the next free number (Q173-Q181 become Q176-Q184 on today's origin/main). Update every reference: the Q150 note and the internal Q178/Q181 mentions in docs/QUESTIONS.md, the m05 scan file, docs/ecosystem/GIVEBACK.md, docs/STATE.md, docs/AUTODEV-LOG.md and the x01 tasks.md. Then regenerate frontend/src/content/ecosystem.json if it carries the numbers.",
  "confirmed": true,
  "reason": "`git grep` on origin/main (tip a1efb6b) shows docs/QUESTIONS.md:431-433 hold Q173 (columns of the old feature matrix, x02 a2), Q174 (nodes not yet in openspec/specs) and Q175 (entry schema defaults), and nothing from Q176 to Q189. The same grep on HEAD shows lines 431-439 hold Q173 (calendar export), Q174 (calendar component), Q175 (FHIR intent) and on to Q181, all M05. `git merge-base HEAD origin/main` is be522c5, so the branch was not rebased onto current origin/main before numbering. I did not re-check the cross-references in the scan file, STATE.md, tasks.md, AUTODEV-LOG.md, GIVEBACK.md or ecosystem.json; the collision in docs/QUESTIONS.md is enough to fail the criterion."
 }
]

# [review] Blocking findings left on m01-snomed-gps-licence-terms-research-2

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 431,
  "severity": "high",
  "claim": "The new question numbers Q173, Q174 and Q175 already exist on origin/main with different content, so the acceptance criterion \"New question numbers are unique on origin/main after rebase\" fails.",
  "fix": "Run `git fetch origin`, rebase onto origin/main, keep the X02 questions Q173-Q175, and renumber the four SNOMED questions to the next free numbers (Q176-Q179 if origin/main still ends at Q175). Update every reference: docs/QUESTIONS.md:431-434; docs/research/snomed-gps-licence.md lines 8, 135, 143, 195-198, 210-211, 243, 256-259; docs/STATE.md:9; docs/AUTODEV-LOG.md:122; openspec/changes/m01-terminology-reference-data/tasks.md:40.",
  "confirmed": true,
  "reason": "`git grep '^\\*\\*Q17[0-9]\\*\\*' origin/main -- docs/QUESTIONS.md` shows Q173 (old feature matrix columns), Q174 (nodes not yet in openspec/specs) and Q175 (entry schema defaults), all x02 a2, at lines 431-433. The same grep on HEAD shows Q173 (bundling the GPS), Q174 (registration), Q175 (exports) and Q176 (i18n) at lines 431-434. `git merge-base HEAD origin/main` returns be522c5, while origin/main's tip is bc1b78b ([X02] a2), so the branch was not rebased before numbering. The cited references in snomed-gps-licence.md, STATE.md:9, AUTODEV-LOG.md:122 and tasks.md:40 all match `git grep 'Q17[3-9]'` on HEAD. I did not run `git fetch`, so origin/main is the local ref and may be further ahead."
 }
]

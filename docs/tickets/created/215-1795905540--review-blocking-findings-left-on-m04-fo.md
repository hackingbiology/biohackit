# [review] Blocking findings left on m04-food-data-licence-research-v2-fresh-q-numbers

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 431,
  "severity": "high",
  "claim": "The new questions Q173, Q174 and Q175 reuse numbers that origin/main already assigns to three x02 a2 landscape questions, so the acceptance criterion (no duplicate question number on origin/main after rebase) fails again.",
  "fix": "Run `git fetch origin`, rebase on origin/main, keep the x02 questions Q173-Q175, and renumber the five food-data questions to the next free ids (Q176-Q180 if origin/main still ends at Q175; re-check at rebase time because other lanes also append). Then confirm `grep -c '^\\*\\*Q<n>\\*\\*' docs/QUESTIONS.md` returns 1 for each new id.",
  "confirmed": true,
  "reason": "`git grep '^\\*\\*Q17[0-9]\\*\\*' HEAD origin/main -- docs/QUESTIONS.md` shows HEAD:431-435 define Q173-Q177 as the USDA, Open Food Facts, Ciqual, Compendium and data-licence questions, while origin/main:431-433 define Q173-Q175 as the x02 a2 questions (feature-matrix columns, nodes without a requirement, entry schema defaults). `git merge-base HEAD origin/main` returns be522c5; `git log origin/main` shows the tip is 0f6fa34 with bc1b78b [X02] a2 in between, so the branch is not rebased on the local origin/main ref. I did not run `git fetch`, so the remote may be further ahead."
 },
 {
  "file": "docs/STATE.md",
  "line": 9,
  "severity": "high",
  "claim": "Every cross-reference to Q173-Q175 in the changed files will point at an unrelated x02 landscape question once merged, including the statement of what blocks TG-i and the Open Food Facts 'medical purposes' gate.",
  "fix": "After renumbering in docs/QUESTIONS.md, update the references in docs/STATE.md:9, the M04 tasks.md:35, docs/AUTODEV-LOG.md:122-123 and docs/research/food-data-licences.md lines 3, 251, 359-363, 369, 371, 376 and 377. Then run `git grep -n 'Q1[6-9][0-9]'` on the five changed files and check each hit against the question it means.",
  "confirmed": true,
  "reason": "`git grep 'Q17[0-9]' HEAD` on the four files shows the cited references exactly: docs/STATE.md:9 (`Q173-Q177 refine\u2026`, `until Fabio answers Q173, Q174 and Q175`, `until Q174 answers\u2026medical purposes`), tasks.md:35, docs/AUTODEV-LOG.md:122-123 and food-data-licences.md lines 3, 251, 359-363, 369, 371, 376, 377. On origin/main Q173-Q175 are the x02 questions, so these ids would resolve to the wrong questions. Same root cause as the first finding, but a distinct set of edits."
 }
]

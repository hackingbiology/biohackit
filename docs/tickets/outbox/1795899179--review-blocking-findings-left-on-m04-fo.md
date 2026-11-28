# [review] Blocking findings left on m04-food-data-licence-research-q141-q142-q143-q145

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 425,
  "severity": "high",
  "claim": "The appended questions Q165-Q168 reuse numbers that current `main` already assigns to four unrelated x02 landscape questions, so they are not the next free numbers and every cross-reference to them will point at the wrong question after merge.",
  "fix": "Rebase on main and renumber the five questions to the next free ids (Q169-Q173 as main stands now; re-check at rebase time), then update every reference in docs/QUESTIONS.md (including the Q168 to Q169 cross-reference), docs/STATE.md, docs/AUTODEV-LOG.md, the TG-i line of tasks.md and sections 6, 7 and 8 of the research document.",
  "confirmed": true,
  "reason": "Branch docs/QUESTIONS.md lines 425-433 define Q165-Q169 for FoodData Central, Open Food Facts, the Compendium, Ciqual and the licence table. `git grep` on main shows docs/QUESTIONS.md lines 421-424 already define Q165-Q168 as the x02 landscape questions (dataset licence, judgements, DOI, legacy matrix cells), and both sides append after Q164 at line 419. The stale ids are also in docs/STATE.md:9 ('Q165-Q169 refine ... TG-i stays blocked until Q165 is answered'), docs/AUTODEV-LOG.md:121, tasks.md:34 and the research document lines 381-418."
 }
]

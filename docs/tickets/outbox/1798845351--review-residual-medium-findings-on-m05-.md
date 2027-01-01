# [review] Residual medium findings on m05-r1a-first-rule-proposals-from-labels

Labels: autodev

[
 {
  "file": "docs/AUTODEV-LOG.md",
  "line": 283,
  "severity": "medium",
  "claim": "The log has three entries for this one task, with contradictory counts (10, 19 and 21 waiting sentences), although the task asks for one line and the last commit says only one is left.",
  "fix": "Delete lines 283 and 284 and keep only line 285 (21 sentences). After any rebase or merge, check that `grep -c \"M05\\] r1 part 1\" docs/AUTODEV-LOG.md` returns 1.",
  "confirmed": true,
  "reason": "Printed lines 283-285: the same entry three times, differing only in '10', '19' and '21 sentences that wait'. first-slice.json has 21 `waits_for` entries, so lines 283 and 284 are false. The body of commit 6fbf009 says 'one is left, with 21 waiting sentences', but its stat shows 1 line added to this file and the three entries are still there. The task asks for one line. I did not check the merge=union explanation; the defect does not depend on it."
 },
 {
  "file": "docs/research/m05-reference-data.md",
  "line": 80,
  "severity": "medium",
  "claim": "The sirolimus comparison lists monitoring after a change of form and with hepatic impairment only for the European Union, although the cited US label also asks for both.",
  "fix": "Quote the section 2.5 sentence of U2 in the US cell, add it to `waiting` in first-slice.json with the same source and hash, and update the counts (rapamycin 7 to 8, sirolimus in blood 4 to 5, total 21 to 22) on the page, in tasks.md, in the one remaining log line and in any test that holds them. State that, for these two cases, only the EU sentences quoted give times.",
  "confirmed": true,
  "reason": "Line 80 has the change of form and severe hepatic impairment only in the EU cell, and the notes at lines 82-87 do not mention the US label on either. The stored text of U2 (5908cd1a...), line 94, section 2.5, recommends monitoring 'for all patients, especially ... in patients with hepatic impairment, when a change in the sirolimus dosage form is made...'. Line 697 says 'Therapeutic drug monitoring is necessary in all patients with hepatic impairment'. Neither sentence is on the page or among the four sirolimus-in-blood entries of first-slice.json. The US cell quotes only the general 'all patients (2.5, 5.17)' sentence, so the side-by-side table suggests a difference that the label does not support. The US sentences on these two cases give no interval."
 }
]

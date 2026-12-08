# [review] Blocking findings left on x05-a3a-v3-lab-value-recognizer-allowlist

Labels: autodev

[
 {
  "file": "backend/demo/patterns.py",
  "line": 23,
  "severity": "high",
  "claim": "A qualifier before the analyte that is cut off by an abbreviation dot or comma ('approx. ferritin 85 ng/mL', 'Roughly, LDL 100 mg/dL') is dropped, and the approximate value is accepted as exact.",
  "fix": "Same mechanism as the previous finding: if the preceding same-line clause held non-analyte text, mark the next numeric clause Skipped('prefix_text'). Add tests for 'approx. ferritin 85 ng/mL' and 'Roughly, ferritin 85 ng/mL'.",
  "confirmed": true,
  "reason": "In _CLAUSE_END, '[.,](?!\\d)' and '(?<!\\d)[.,]' end the clause at the '.' in 'approx.' and at the ',' in 'Roughly,'. The first clause has no digit, so it returns None. The second clause, ' ferritin 85 ng/mL', is Accepted, and _qualified_after cannot see backwards. Without the punctuation, 'approx ferritin 85' would be caught as prefix_text, because 'approx ferritin' is not a known analyte. This is the same root cause as the previous finding, with the abbreviation-dot variant. It breaks the task's rule that 'about, around, at least' give prefix_text. I did not run it."
 }
]

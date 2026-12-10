# [review] Residual medium findings on x05-a3a-v4-whole-line-lab-recognizer

Labels: autodev

[
 {
  "file": "backend/demo/patterns.py",
  "line": 23,
  "severity": "medium",
  "claim": "recognize_text splits on '|' and tab and judges each cell alone. A value cell that fully matches is accepted even when a neighbouring cell on the same physical line holds a qualifier or comparator ('approx.', 'Roughly', '<'), so a censored or approximate value can be stored as exact.",
  "fix": "Split only on newlines. When a line contains '|' or a tab, accept it only if every non-empty cell is a recognised analyte, number or unit token. Otherwise drop the whole line, using the reason from the failing cell. Add tests for 'ferritin 85 ng/mL | approx.', 'Roughly\\tLDL 100 mg/dL' and '| ferritin 5 ng/mL | < |'.",
  "confirmed": true,
  "reason": "I read patterns.py. Line 23 defines _CELL_SEPARATORS as [\\n\\r|\\t]. recognize_text (line 112) splits on it and calls _recognize on each cell separately (line 115). A cell like 'ferritin 85 ng/mL' fullmatches and is Accepted, while the neighbouring 'approx.' cell is only counted as no-exact-match. Nothing ties the two cells together. I did not run it or check whether test_patterns.py covers this. The task text does say 'split on table-cell separators', so the splitting is deliberate. The cross-cell leak still conflicts with the stated 'any other word on the line drops the whole line' rule and with the 'comparator' and 'qualifier word' content in the any-other-content-dropped scenario."
 }
]

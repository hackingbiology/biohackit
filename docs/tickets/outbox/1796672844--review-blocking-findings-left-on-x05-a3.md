# [review] Blocking findings left on x05-a3-deterministic-extraction

Labels: autodev

[
 {
  "file": "backend/demo/patterns.py",
  "line": 16,
  "severity": "high",
  "claim": "Censored or approximate values ('<5', '>300', '~5', '\u22645') are stored as exact values.",
  "fix": "Add <, >, ~, \u2264, \u2265 and \u2248 to the NUMBER lookbehind, or count a value preceded by one of them as value:censored_or_approximate and write no record. Add a test with '<5 mg/dL' and '~5 mg daily'.",
  "confirmed": true,
  "reason": "The NUMBER lookbehind at patterns.py:16 excludes only word characters, '.', ',', '/' and '-', so '<5 mg/dL' matches value 5. words_before drops the bare '<' token because it has no alphanumeric character. The analyte then resolves and _lab writes value 5 as exact. No other check for comparators exists in backend/demo."
 }
]

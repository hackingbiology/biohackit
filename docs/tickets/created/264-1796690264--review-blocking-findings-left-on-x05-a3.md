# [review] Blocking findings left on x05-a3a-lab-value-extraction-censored-safe

Labels: autodev

[
 {
  "file": "backend/demo/patterns.py",
  "line": 32,
  "severity": "high",
  "claim": "Unlisted comparator and approximation symbols (\u2266 \u2267 \uff5e \u223c \u2243 \u301c \ufe64 \ufe65) pass as exact values, because normalise() deletes the symbol and the analyte still resolves.",
  "fix": "Add \u2266\u2267\uff5e\u301c\u223c\u2243\u2245\ufe64\ufe65 to the cmp class and COMPARATOR_CHARS. Better, refuse any symbol (Unicode category Sm/So, or any character that is not a letter, digit, space, ':' or '=') between the analyte and the number. Add these cases to the censored test.",
  "confirmed": true,
  "reason": "Read patterns.py. The cmp class at line 11 and COMPARATOR_CHARS at line 32 are both `<>~\u2264\u2265\u2248\u2a7d\u2a7e\uff1c\uff1e\u2272\u2273`, so \u2266, \u2267, \uff5e, \u223c, \u2243, \u301c, \ufe64 and \ufe65 are absent. The number look-behind `(?<![\\w.,])` accepts them, and has_comparator_before only checks COMPARATOR_CHARS, so skip stays ''. I did not execute the code. The claim that normalise() deletes the symbol is from the finding's evidence; I did not open normalise()."
 },
 {
  "file": "backend/demo/patterns.py",
  "line": 26,
  "severity": "high",
  "claim": "TRAILING omits common censoring qualifiers: 'or greater', 'or so', 'and higher/lower/more/less', 'at most/least' and 'max/min' after the value. A censored value such as '300 mg/dL or greater' is stored as exact.",
  "fix": "Extend TRAILING with or\\s+(?:greater|fewer|smaller|so|thereabouts), and\\s+(?:higher|lower|more|less|greater), at\\s+(?:least|most), max(?:imum)?|min(?:imum)?, give\\s+or\\s+take. Add each phrase to the censored test.",
  "confirmed": true,
  "reason": "Read lines 24-29. The 'or' list is less|more|lower|higher|below|above|under|over, with no 'greater' and no 'so'. The 'and' list is above|below|up|under|over, with no higher/lower/more/less. There is no trailing 'at most/least' or max/min. The leading cmp group handles 'at least' only before the number. So ' or greater' after the unit matches nothing in TRAILING and skip is ''. I did not execute the code."
 }
]

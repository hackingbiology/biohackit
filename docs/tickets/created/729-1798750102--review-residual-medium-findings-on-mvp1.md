# [review] Residual medium findings on mvp1-00-p1-reviewed-reference-rows

Labels: autodev

[
 {
  "file": "backend/terminology/seed_review.py",
  "line": 59,
  "severity": "medium",
  "claim": "The factor check accepts a number whose quoted value is scaled by a word or a Chinese character (percent, million, \u4e07, \u767e\u5206\u4e4b) or that is a spaced exponent (\"10 ^ 18\"), so a factor wrong by orders of magnitude passes the code gate.",
  "fix": "In _NOT_AFTER also refuse an optional space followed by percent, per cent, thousand, million or billion (case-insensitive, with a word boundary) or one of \u5341\u767e\u5343\u4e07\u4ebf. In _NOT_BEFORE also refuse \u767e\u5206\u4e4b, \u5343\u5206\u4e4b and \u4e07\u5206\u4e4b (each with and without a following space) and '^' followed by a space. Add each form to test_a_part_of_a_number_is_not_found, and keep the cases of test_a_whole_number_is_found passing, including '\u4e58\u4ee518.5\u3002'.",
  "confirmed": true,
  "reason": "Checked by reading the patterns; my attempts to execute the function were blocked by the permission mode, so this is a trace, not a run. _NOT_AFTER (lines 59-62) refuses percentages only through the symbols in `\\s?[%\u2030^]`, and has no alternative for ' percent', ' per cent', ' million' or '\u4e07'. In _NOT_BEFORE (lines 54-57) the one-character class contains '^' but not '\u4e4b', and the only lookbehinds across a space are for '/', '\u00f7', digit groups and ':', so '10 ^ 18' and '\u767e\u5206\u4e4b18' are not blocked. The _SIGNS translation and the whitespace collapsing do not change these forms. The equivalents '18%', '18 %' and '10^18' are listed as refused in backend/tests/test_reviewed_rows.py:636-642, but none of the claimed forms is tested. seed/README.md:44-47 says a factor that is part of a power or a percentage is refused, and Q3454 (docs/QUESTIONS.md:1328) says the same and that a doubtful case is refused, so the code does not meet its documented rule. seed_loader.py:192 is where the loader calls this check on the factor. Medium, not higher: a wrong row also needs a wrong 'confirmed' review, and no real conversion is committed in this task."
 }
]

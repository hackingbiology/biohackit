# [review] Residual medium findings on m05-b2a-rule-file-checks-and-storing

Labels: autodev

[
 {
  "file": "backend/terminology/seed_quotes.py",
  "line": 102,
  "severity": "medium",
  "claim": "A quotation, or a preparation text, that cuts a hyphenated word is accepted as whole, so \"yearly\" can be taken from \"half-yearly\" and \"fasting\" from \"non-fasting\".",
  "fix": "In quotation_sha256, when the quotation starts with a letter, also refuse a match preceded by a letter or digit plus a joining hyphen, e.g. `(?<![^\\W\u3400-\u9fff][\\-\u2010\u2011])`. When it ends with a letter, add the mirrored lookahead `(?![\\-\u2010\u2011][^\\W\u3400-\u9fff])`. Add refusal tests: \"yearly, test Marker B\" in \"half-yearly, test Marker B\", \"weekly\" in \"bi-weekly\", and preparation text \"fasting sample\" against the quote \"non-fasting sample\".",
  "confirmed": true,
  "reason": "Read lines 93-108. For a quotation that starts with a letter, the only guard is `(?<!_LETTER)`, and '-' is not a letter. The dash guards at lines 102-105 apply only when the quotation starts or ends with a digit. interval_days then sees only the cut quote, so the `_JOIN` and 'half' guards of _NOT_ONE_UNIT have nothing to match, and it gives 365. _preparation_columns (seed_rules.py:173) uses the same function, so the 'non-fasting' case passes too. The docstring and SEED-FORMAT.md line 109 say that a cut word is refused. The tests only cut unhyphenated words. Traced by reading, not executed."
 },
 {
  "file": "backend/terminology/seed_quotes.py",
  "line": 118,
  "severity": "medium",
  "claim": "For a compound interval such as \"every 1 year 6 months\" or \"every 2 years and a half\", the first part alone is accepted as the whole interval, so a wrong number of days is stored.",
  "fix": "In _has_single and _has_pair, also refuse a match when the text after the unit continues the same interval: `,?(?: and)? a half`, or `,?(?: and)? ` followed by a number (digits or words) and a smaller unit. Keep \"every 5 weeks at first and every 7 months\" and \"every 5 weeks to 7 months\" accepted. Add refusal tests for \"every 1 year 6 months\", \"every 1 year and 6 months\", \"every 2 years and a half\" and \"every 3 months and a half\".",
  "confirmed": true,
  "reason": "Read lines 111-135. _NOT_ALONE is searched only in the text before the match, and after the unit only `(?!_LETTER)` is checked. For 1/year in 'every 1 year 6 months', the text before is 'every ', which matches no branch, and _stands('1', 'every ', ' year') holds, so the result is 365. The second part is refused on purpose (line 77 and the test 'after 1 year 7 months'), and ' and a half' is refused only for wordings (line 139). No test or entry in docs/QUESTIONS.md accepts the first part alone. Traced by reading, not executed."
 },
 {
  "file": "backend/terminology/seed_quotes.py",
  "line": 120,
  "severity": "medium",
  "claim": "When a source gives alternatives with the longer one first, the longer interval is accepted and the shorter one is hidden, against the rule that the shorter counts (Q2852).",
  "fix": "In _has_single, _has_pair and _has_wording, after a match detect a following range or alternative (to, or, up to, a dash or a slash, with an optional 'every' or 'at least') that leads to a number with a unit or to a wording. Refuse the row when that second member is shorter in days, or when its days cannot be computed. Keep \"every 5 weeks to 7 months\" and \"weekly to monthly\" accepted. Add refusal tests for \"every 12 months or every 6 months\", \"yearly or every 6 months\" and \"every 3 months or 6 weeks\".",
  "confirmed": true,
  "reason": "Read lines 61-64, 118-143 and Q2852/Q3800 in docs/QUESTIONS.md. The guards look only backwards. For 12/months in 'every 12 months or every 6 months' nothing blocks the match, so it gives 365, while 6/months is refused because _IN_A_RANGE matches '12 months or every '. 'yearly or every 6 months' gives 365 the same way, since _has_wording only refuses a letter, '-' or ' and a half' after the wording. Q3800 has the file give the first member when there are two units, but its example is shorter-first, and Q2852 says the shorter counts. The tests cover only shorter-first forms. Traced by reading, not executed."
 },
 {
  "file": "backend/planning/seed_rules.py",
  "line": 206,
  "severity": "medium",
  "claim": "A proposal can avoid the range and count guards by quoting a shorter fragment, because the interval is checked only inside the quote and never against its surroundings in the source text.",
  "fix": "In proposal_problem, once the quotation is located in `text`, run the interval checks again on the quotation extended to its whole sentence, or refuse a quotation whose interval is preceded or followed in the text by a range, count or compound form. If the quotation occurs more than once, one occurrence that passes is enough. Add refusal tests for quote \"6 months\" with text \"test every 3 to 6 months\", and quote \"every 6 months\" with text \"twice every 6 months\". Update SEED-FORMAT.md.",
  "confirmed": true,
  "reason": "Read seed_rules.py:205-213 and seed_quotes.py:93-108. _own_columns gets only fields['quote'], and the text is used only by quotation_sha256. Its digit lookbehinds block a preceding digit or dash but not 'to ', so '6 months' is found in 'test every 3 to 6 months' and gives 180, the longer end. 'every 6 months' from 'twice every 6 months' also passes, since only a preceding letter is refused. SEED-FORMAT.md lines 113-120 list both forms as refused, and its closing list of what is left to the review does not name this case. proposal_problem holds the source text, so it can detect the cut. Traced by reading, not executed."
 }
]

# [review] Residual medium findings on x02-b04-entries-lab-first-commercial

Labels: autodev

[
 {
  "file": "data/landscape/entries/lab-first-commercial/insidetracker.json",
  "line": 94,
  "severity": "medium",
  "claim": "`genomic-interpretation` is `yes` on a quotation that names neither DNA, a genome nor a variant, so the quotation does not carry the cell.",
  "fix": "Extend the quotation, word for word after a new fetch of https://www.insidetracker.com/science, with the preceding sentence(s) of the same paragraph that tie these traits to the user's DNA. If the extended quotation still does not meet the 'meaning of variants' criterion, set the cell to `unknown` and correct the counts (106\u2192105, 46\u219245 feature cells, 29\u219228 `yes`) in tasks.md:21, docs/STATE.md:111 and docs/AUTODEV-LOG.md.",
  "confirmed": true,
  "reason": "insidetracker.json:94-98 holds exactly the quoted text, which has no mention of DNA, genes or variants. taxonomy.json:394 requires the source to show the entry 'reports the meaning of variants found in the user's data', and landscape-method.md:88 says a reader who sees only the quotation must see why the value was chosen. I fetched the page today: the sentence sits in a paragraph about DNA under 'Your inputs run the show', so the tie to DNA exists on the page but is not in the quotation. The WebFetch summary reported that the paragraph does not use the words 'gene' or 'genetic variant'; I did not get the paragraph verbatim."
 },
 {
  "file": "data/landscape/entries/lab-first-commercial/siphox.json",
  "line": 75,
  "severity": "medium",
  "claim": "The privacy claim 'may sell Aggregated Data' rests on a sentence fragment cut before its subject and verb, so the quotation does not show whether selling is permitted, conditional or denied.",
  "fix": "Add the governing clause to the quotation, copied word for word after a new fetch of https://siphoxhealth.com/policies/privacy-policy: the lead-in that begins 'We may disclose the Aggregated Data about our users, and information that does not identify any individual, without restriction, including:' followed by the list item 'selling Aggregated Data for medical research/bio tech research purposes.' The value can stay as worded, since the page supports 'may'.",
  "confirmed": true,
  "reason": "siphox.json:72-75: the value says 'may sell' but the quotation after '[\u2026]' is a bare list item with no subject or verb, so it fails landscape-method.md:88. I fetched the policy today: the fragment is a bullet under 'We may disclose the Aggregated Data about our users, and information that does not identify any individual, without restriction, including:' (returned to me in two segments by WebFetch, so re-copy it from the page). The value is therefore factually supported and only the quotation is deficient; nothing needs dropping."
 }
]

# [review] Residual medium findings on x02-a1-landscape-method-v2

Labels: autodev

[
 {
  "file": "docs/research/landscape-method.md",
  "line": 130,
  "severity": "medium",
  "claim": "The re-verification rules contradict the Q260 default: a migration-list entry whose pages cannot be fetched is written with `unverified-legacy` cells, but part 6 as written turns those cells into `unknown` at the first re-verification, so the legacy value is lost; the method does not say which rule wins.",
  "fix": "State in part 6 that the \"page is gone \u2192 `unknown`\" rule applies to `yes`/`partial`/`no` and facet values only. An `unverified-legacy` cell is replaced only when a current page of the entry was actually fetched; otherwise it stays `unverified-legacy` (with its `legacy_value`) and the entry stays due. Add the same sentence to the Q257 or Q260 default in docs/QUESTIONS.md.",
  "confirmed": true,
  "reason": "Read docs/research/landscape-method.md in full, plus Q257 and Q260 in docs/QUESTIONS.md (lines 441, 444), proposal.md:15 and data/landscape/README.md:123-125,150. All quoted text is present as cited. Line 72 and Q260 write an unfetchable migration entry with `unverified-legacy` cells and call it \"kept\". Line 147 makes it due from the day it is written. Line 129 re-reads \"every value of the entry that has evidence\", and a legacy cell carries a triple (line 113). Line 130 and Q257 then send the value back to `unknown` when the source cannot be fetched, \"not kept on the strength of the old quotation\", with no exception for legacy cells. Line 132 defines legacy re-verification as \"reading a current page\" but does not cover the case where no page can be read. proposal.md:15 says old cells are kept as `unverified-legacy` \"until they have been re-verified with evidence\", which a wipe to `unknown` without evidence contradicts. Nothing in the method, Q257 or Q260 says which rule wins, so e1 would have to guess. Real under-specification in a docs-only task, so medium is right."
 }
]

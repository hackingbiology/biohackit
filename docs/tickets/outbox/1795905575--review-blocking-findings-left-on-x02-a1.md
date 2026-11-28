# [review] Blocking findings left on x02-a1-landscape-method

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 431,
  "severity": "high",
  "claim": "Q173\u2013Q175 added by this branch are already taken on origin/main by task a2 with different meanings, so the method's Q173/Q174/Q175 references point at the wrong questions and acceptance item 2 fails.",
  "fix": "Rebase on origin/main, renumber the eight questions to Q176\u2013Q183, and update every Qnnn reference in landscape-method.md (header, sections 2\u201312, section 14 table), tasks.md, STATE.md and AUTODEV-LOG.md; fix the STATE 'Next' text (a2 is done).",
  "confirmed": true,
  "reason": "grep on the branch: docs/QUESTIONS.md:431-433 are Q173 \"How an `unverified-legacy` cell is stored (x02 a1)\", Q174 \"Decision rules for `partial` and `no`\", Q175 \"Inclusion and exclusion\". `git show origin/main:docs/QUESTIONS.md` has at 431-433 Q173 \"Columns of the old feature matrix (x02 a2)\", Q174 \"Nodes whose biohack.it requirement is not yet in `openspec/specs`\", Q175 \"Entry schema defaults (x02 a2)\"; main has no Q176+. landscape-method.md:10 and the section 14 table (:259-266) key every default to Q173\u2013Q180. Collision is real. Not checked: the STATE.md and AUTODEV-LOG.md lines."
 },
 {
  "file": "docs/research/landscape-method.md",
  "line": 135,
  "severity": "high",
  "claim": "The 'fixed' legacy-column mapping sends four columns to facets, but the taxonomy and schema on main map them to feature nodes and the facet schema cannot hold `unverified-legacy`, so segment lanes get two opposing instructions.",
  "fix": "Replace the table in section 6 rule 6 with: all eight yes/no columns go to the node named in `legacy_columns` of taxonomy.json; drop `A facet may hold unverified-legacy` for those four facets; rewrite the matching default.",
  "confirmed": true,
  "reason": "landscape-method.md:135 says \"the mapping is fixed here and a segment task does not choose its own\"; :139-142 send Open source, Open data, Standards-coded and Self-hosting to facets; :146 says a facet may hold `unverified-legacy`. origin/main:data/landscape/README.md says \"Eight map to one feature node each\" and maps those four to `open-source`, `open-data`, `standards-coding`, `self-hosting`. origin/main entry.schema.json `scaleFact` enum is [yes, partial, no, unknown], the hosting_model item enum is [saas, self-hosted, local-first, unknown], and `fact` has additionalProperties false. The method's facet import cannot validate and contradicts the merged README."
 },
 {
  "file": "docs/research/landscape-method.md",
  "line": 104,
  "severity": "high",
  "claim": "The method stores `unverified-legacy` with no evidence and keeps it when nothing can be fetched, while the schema on main requires url, fetched and quote for it and says a legacy cell without a quotation is `unknown`.",
  "fix": "Align section 5 rule 5, section 12 steps 3 and 6 and cases A\u2013C with the schema (legacy cell = `legacy_value` + capture url/date/quote, else `unknown`), state that capture evidence on a legacy cell is not project evidence and is excluded from the freshness count, and record the remaining disagreement as a new question.",
  "confirmed": true,
  "reason": "landscape-method.md:91 gives `unverified-legacy` evidence \"none yet\"; :103 keeps it `unverified-legacy` when no primary source could be fetched; :104 keeps \"the old claim ... and a pointer to the legacy file\"; :221 starts legacy cells as `unverified-legacy`. origin/main entry.schema.json `cell` requires url, fetched and quote for every value other than `unknown`, requires `legacy_value` for `unverified-legacy`, and has additionalProperties false, so there is no pointer field. origin/main README: the evidence comes from the captures in `analysis/sources/` dated 2026-08-20, and \"If no quotation can be found there, the cell is `unknown`\". This is a difference in the rule, not only the field name or encoding that :9 lets the schema win on. It also conflicts with :78, where a fetch date always means the project's own source said this on that day."
 },
 {
  "file": "docs/research/landscape-method.md",
  "line": 133,
  "severity": "high",
  "claim": "The reuse-decision rule cannot be followed with the schema on main: it demands a URL and quote, forbids a path alone and records the scan's category word for word, all of which the schema refuses.",
  "fix": "Rewrite section 6 rule 4 to the schema's form (`scan` path + `decided` date) and say the facet stays `unknown` until Fabio gives the mapping from the four scan categories to the five schema values; keep the spec-vs-schema gap as the question.",
  "confirmed": true,
  "reason": "landscape-method.md:133: \"the facet carries the full triple\", \"it does not write a path alone\", \"the entry records the scan's category word for word\". origin/main entry.schema.json `reuseDecision` has additionalProperties false, properties only `value` (enum adopt, integrate, learn-from, watch, avoid, unknown), `scan` (pattern ^docs/ecosystem/...\\.md$) and `decided`; there is no url or quote. origin/main README: \"it has no URL and no quotation\". An entry written by the method's rule fails the schema. Not checked: the four scan category words at docs/ecosystem/README.md:21-26; any word outside the enum fails regardless."
 }
]

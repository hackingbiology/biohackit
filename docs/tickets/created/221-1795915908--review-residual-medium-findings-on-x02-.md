# [review] Residual medium findings on x02-b01-entries-biohacker-os

Labels: autodev

[
 {
  "file": "data/landscape/entries/biohacker-os/get-based.json",
  "line": 85,
  "severity": "medium",
  "claim": "The `maintainers` facet records a contributor count (16) whose quotation is an HTTP `Link` header rather than text of the page at `url`, and the quantity differs from the maintainer fact in the repo's own scan of the same project.",
  "fix": "Set `maintainers` to `unknown` and keep Q281 open; or cite evidence whose response body states the fact, worded as contributors rather than maintainers and consistent with docs/ecosystem/getbased-watch-2026-11.md:7. aurboda.json uses the same Link-header method per Q281 (file not opened) and needs the same check.",
  "confirmed": true,
  "reason": "Read get-based.json:85-90: the value is \"16 contributors listed by the GitHub API\u2026\" and the quote is `contributors?per_page=1&anon=1&page=16>; rel=\"last\"`, which is Link-header syntax, not JSON body. docs/QUESTIONS.md:440 (Q281) states the count \"is read from the `Link` header\". data/landscape/README.md:109 and schema/entry.schema.json:192 require the quote to be copied word for word from the page at `url`. entry.schema.json:150 defines the facet as who maintains the entry (\"an organisation or a count\"), and getbased-watch-2026-11.md:7 says \"essentially a single maintainer\", so 16 contributors is a different quantity, though not a strict contradiction because the value is worded as contributors. The live API call was not possible (curl was denied), so the number 16 itself is unverified; the confirmation rests on the repo evidence only."
 },
 {
  "file": "data/landscape/entries/biohacker-os/protocol.json",
  "line": 29,
  "severity": "medium",
  "claim": "Q279 justifies Protocol's `open-data: unknown` by saying analysis/sources/ has no supporting sentence, but claude-landscape.md:12 has one that names Protocol (\"zero open data\"); the stated reason is false, and Q277 does not mention the second, peptide-tracker \"Protocol\".",
  "fix": "Preferred: keep `open-data` as `unknown` and correct Q279 (and Q277) to say that the sentence at analysis/sources/claude-landscape.md:12 exists but describes a \"Protocol\" among peptide trackers, whose identity with this entry is uncertain (competitors.json:482). Alternative, only if the identity is accepted: `unverified-legacy` with `legacy_value: \"no\"` and quote \"zero open data\" from the Claude capture, with the capture's fetch date checked first.",
  "confirmed": true,
  "reason": "Read protocol.json:29 (`\"open-data\": {\"value\": \"unknown\"}`) and docs/QUESTIONS.md:438, where Q279 lists Protocol \"Open data \u2013\" among cells with \"no supporting sentence in `analysis/sources/`\". analysis/sources/claude-landscape.md:12 reads \"tutta la nicchia peptidi (Protocol, PeptIQ, \u2026) \u2026 Tutti chiusi, dati locali o proprietari, zero open data, zero interoperabilit\u00e0\". analysis/competitors.json:443 has `open_data: false` for Protocol, with the Claude share URL at line 479 and the note \"May be two different products with the same name\" at line 482. chatgpt-landscape.md:77 says nothing on open data. So the Q279 statement is inaccurate for this cell. The `unknown` value is itself defensible given the identity doubt, so the real defect is the wrong justification in QUESTIONS.md. Q277 (line 436) does say competitors.json marks the identity as uncertain but does not mention the peptide-tracker listing. The finding's proposed fetch date of 2026-08-20 for the Claude capture was not checked."
 }
]

# [review] Residual medium findings on x04-b2a-search-adapter-sqlite-fts5

Labels: autodev

[
 {
  "file": "backend/terminology/search_backends/sqlite.py",
  "line": 169,
  "severity": "medium",
  "claim": "SQLite typo scoring builds trigrams without pg_trgm's word-boundary padding. Single-letter typos that pass the 0.5 cut-off on Postgres can fall below it on SQLite, so the typo-tolerance scenario is weaker than on Postgres.",
  "fix": "Pad query words as pg_trgm does (two leading spaces, one trailing space) and score them against a column padded the same way. Keep the unpadded in-word grams for the FTS5 trigram MATCH pre-filter. Add tests for 'calxium', 'lipjd' and a 3-letter code-like word, each with the expected single code.",
  "confirmed": true,
  "reason": "I read sqlite.py:169-180. `_trigrams` takes only in-word 3-grams (`word[i:i+3]` for i in range(len(word)-2)). `_share` counts a gram as a hit when `instr(lower(col), gram) > 0`, divided by the number of grams. Neither step adds boundary padding. The finding's arithmetic matches this code. For 'calxium' the grams are {cal, alx, lxi, xiu, ium}. Only cal and ium occur in 'calcium', so the score is 2/5 = 0.4, below the 0.5 cut-off (SIMILARITY_CUTOFF). With pg_trgm-style padding the query has 8 grams and 5 would match, giving 0.625. Words of 1 to 2 letters produce no grams at all. I did not run the queries. The shortfall is real but limited to short words and typos near word boundaries. The 'glucse' and 'fructosmine' tests pass because those words are long enough to keep enough inner grams."
 }
]

# [review] Residual medium findings on e01-t4a-substances-pubchem-main-names

Labels: autodev

[
 {
  "file": "backend/catalog/linking.py",
  "line": 82,
  "severity": "medium",
  "claim": "An entry can be linked to an unrelated substance typed by staff, only because one synonym of that substance cites the review's address as its source. The names are never compared.",
  "fix": "Store the entry-to-substance link explicitly, for example a former-substance field that survives a change of kind, and use it instead of the free-text `source`. At minimum, also require that the candidate's name or its synonym from that source equals the entry's main normalised name, and otherwise create a new substance. Keep `test_a_kind_changed_away_and_back_keeps_one_substance` passing. Add a test with an unrelated staff substance whose synonym cites the review URL.",
  "confirmed": true,
  "reason": "Confirmed by reading the code; not executed. linking.py:83-86 returns the only free substance that has any synonym with source == the review url, before the main-name, ambiguous and shared checks at lines 87-91. create_synonym (substances/synonyms.py:84) accepts any source text up to SOURCE_MAX, and the synonyms endpoint calls it (views.py:165), so a synonym typed by staff can carry that address. For an entry with no substance, link_entries (lines 124-133) then sets entry.substance to that substance and _add_names adds the entry's names to it. apply_name_rule (lines 142-153) accepts the main name by rule on it, and apply_code_rule/_write_code can write the entry's CID on it if it holds no other CID. If the names agree on a CID, or the substance already has any code, resolve_name returns the wrong substance without a review. This contradicts the default of Q2671 (docs/QUESTIONS.md:1080: a staff substance is reused only when it is the only free one with the same main name). design.md:43 allows a free one 'that this review named before', but a synonym typed by staff is not a name given by the review, and the code cannot tell the two apart. The tests in test_catalog_linking.py cover reuse by name (line 340) and a kind changed away and back (line 316), but not a staff synonym that cites the review address. Medium fits: it needs a specific staff citation and an entry not linked yet, but the result is a silent wrong identity."
 }
]

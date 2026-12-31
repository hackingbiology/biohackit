# [review] Blocking findings left on mvp1-c1a-scope-visibility-reference-data

Labels: autodev

[
 {
  "file": "openspec/changes/mvp1-first-release/design.md",
  "line": 116,
  "severity": "high",
  "claim": "The design records whether an age limit is included, but not whether a range or threshold bound is, so a source that states a strict limit gives a wrong status at the boundary.",
  "fix": "Record in the file whether each bound is included, as quoted (`low_included`, `high_included`), and store and use it in `status_of` and `range_status`. Alternatively, refuse and report rows whose wording does not match the inclusive rule. Name bound inclusion in review step 4 and add a scenario for a value equal to a strict bound.",
  "confirmed": true,
  "reason": "Design lines 105-106 require only low/high and unit. Inclusion is recorded for age limits only (line 116), and review step 4 (line 131) lists only 'age limits included or not'. `status_of` (backend/core/result_ranges.py:53-58) and `range_status` (backend/terminology/services.py:54-62) both treat bounds as inclusive. A quoted 'X or higher is critical' passes the number check, but a value of exactly X returns `inside`. Neither the spec delta nor Q2845-Q2869 mentions strict bounds."
 },
 {
  "file": "openspec/changes/mvp1-first-release/design.md",
  "line": 90,
  "severity": "high",
  "claim": "Replacing a monitoring rule with a new version restarts the due date of everyone it applies to, so an overdue safety test stops being overdue.",
  "fix": "Keep a separate day on which the rule's identity first came into use. New versions, and rows that name the old identity in `replaces`, inherit it, and M05 3.5 uses it as the start of the reason. Add a scenario that a new version of a rule does not reset an overdue test, and list the M05 correction in task 0.0.",
  "confirmed": true,
  "reason": "Design lines 61, 64 and 90 make `active_since` belong to each version: the old one is cleared and the new row is activated. M05 design.md:81 takes the start as the latest of several days including `active_since` of the rule, and line 84 sets Due as the later of the start and last result + interval. A version activated after the old due date therefore moves Due to the activation day and erases the overdue days. The M05 spec also counts 'the day its rule became active'. Section 6 keeps M05 3.5 as the engine, and neither the design nor the measurement-planning delta handles the effect."
 }
]

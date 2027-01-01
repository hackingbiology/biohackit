# [review] Residual medium findings on m05-b10a-planner-page-read-only

Labels: autodev

[
 {
  "file": "frontend/src/lib/planner-strings.ts",
  "line": 122,
  "severity": "medium",
  "claim": "The `rule_contested` gap shows the sentence written by the AI reviewer with no AI label, as if it were the platform's own explanation.",
  "fix": "Attribute the text in both templates (rule_contested and rule_contested_core) in en, it and zh, and in design 6.6 (design.md:190), e.g. 'A rule for {substance} ({marker}) is under review, so it was not used. The AI review says: {text}'. Update the exact-string tests.",
  "confirmed": true,
  "reason": "planner-strings.ts:122-123 end with the bare {text} in all three languages, and gapSentence (line 260) fills it from gap.review_text. selectors.py:216 and panel.py:309 take that value from the rule's stored review_text. The spec heading is 'Safety rules are static, cited and reviewed by AI', and its contested scenario speaks of 'the AI review of a rule'. PlannerView.tsx:71-90 renders the sentence under 'What we could not check' with no AI label. The same field under 'Why' is labelled 'Reviewed by AI ({tool}) on {date}' (line 66). Design.md:190 prescribes the unlabelled wording, but the frozen criterion that AI words are labelled takes precedence, so the design line needs the same correction."
 },
 {
  "file": "frontend/src/components/planner/PlannerWhy.tsx",
  "line": 58,
  "severity": "medium",
  "claim": "Under 'Why', a Safety Core reason whose interval is not used says the plan uses a rule 'for the same substance', although a Safety Core reason has no substance.",
  "fix": "Add a second wording in en, it and zh for reasons without a substance (e.g. 'The plan uses the interval of another Safety Core rule for the same test.'), choose it in intervalText when reason.substance === null, record it in design 6.6 (design.md:192), and test it with two safety_core reasons.",
  "confirmed": true,
  "reason": "intervalText (PlannerWhy.tsx:55-59) adds t.otherInterval whenever interval_days is not null and gives_interval is false, without looking at code or substance. The only wording is 'another rule for the same substance' (planner-strings.ts:57, same meaning in it and zh). The state is reachable: panel.py:200-225 yields one safety_core reason per applying rule, with substance null and gives_interval true only for the giver. RULE_IDENTITY in planning/models.py:30-36 includes age band and sex, so a general and an age-specific Safety Core rule for one marker can both be in use and both apply. Declared reasons cannot reach this branch, because panel.py:246 sets gives_interval whenever they have an interval. Design.md:192 gives the same single wording and does not cover the Safety Core."
 }
]

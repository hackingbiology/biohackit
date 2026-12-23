# [review] Residual medium findings on m03-tgl3b-substance-review-queue-synonym-pages

Labels: autodev

[
 {
  "file": "frontend/src/components/SubstanceReviewQueue.tsx",
  "line": 86,
  "severity": "medium",
  "claim": "lang attribute is set from free-text API language without validating it as a BCP 47 tag.",
  "fix": "Set lang only when the value is a well-formed tag (for example via Intl.getCanonicalLocales in try/catch), using one shared helper in both components. Add a test with an invalid value such as \"Italian words\".",
  "confirmed": true,
  "reason": "SubstanceReviewQueue.tsx:86 and SynonymApproval.tsx:44 pass `language || undefined` straight to lang. backend/substances/synonyms.py:148 takes language as free text with a 35-character limit and no tag check. An invalid lang value is a real WCAG 3.1.2 problem."
 },
 {
  "file": "frontend/src/lib/i18n.ts",
  "line": 1501,
  "severity": "medium",
  "claim": "The text 'Approved. It now resolves this name.' can be false after an approval.",
  "fix": "Change the text to say only what the API confirmed, e.g. 'Approved. This synonym is now marked as reviewed.', and update the tests that check the string.",
  "confirmed": true,
  "reason": "The string is at i18n.ts:1500. In synonyms.py, _classify returns SEVERAL_SUBSTANCES when more than one substance has a reviewed synonym with the same name (lines 101-102). resolve_name queues the name again as NO_CODE when the substance has no codes (lines 153-155). In both cases the name still does not resolve after approval."
 }
]

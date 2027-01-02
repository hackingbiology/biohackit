# [review] Residual medium findings on mvp1-13a-what-i-take-page

Labels: autodev

[
 {
  "file": "frontend/src/lib/taking-strings.ts",
  "line": 91,
  "severity": "medium",
  "claim": "The `/taking` page drops the dose's provenance tag and source, so an animal-derived dose, including a per-body-weight one, is shown with no marking, although the spec requires the marking and source to be displayed with a per-weight value.",
  "fix": "Add `provenance` and `provenance_source` to `TakenItem.dose` in taking.ts. When provenance is set, render the tag and its source beside the dose, with words in English, Italian and Chinese in taking-strings.ts. Add Jest assertions for a human-derived and an animal-derived per-weight item.",
  "confirmed": true,
  "reason": "Checked by reading and grep; no test was run. doseText (taking-strings.ts:91-94) returns only amount and unit, or the perWeight sentence, and TakingList.tsx:25 uses it for the dose row. The dose type at taking.ts:27 has only amount, unit and basis, and a grep for 'provenance' finds nothing in TakingList.tsx, taking.ts, taking-strings.ts or taking.test.tsx. The data is sent: taking.py:124 uses _dose(), which returns provenance and provenance_source (daily_schedule.py:31-32). The open change s01-spec-discovery, specs/interventions-and-catalog/spec.md:12, 22 and 27, requires a per-weight value to be shown with its provenance marking and source. ProtocolDetail.tsx:63-64 and PublicProtocolDetail.tsx:55 already render the source. design-taking.md does not mention provenance, so it records no exception. The e2e fixture has a human-derived item with a source (taking.json:39-40), but the Jest file never mentions provenance. The explicit display requirement covers per-weight doses; marking absolute doses too would match ProtocolDetail."
 }
]

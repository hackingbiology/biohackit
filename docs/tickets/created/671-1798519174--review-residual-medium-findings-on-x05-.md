# [review] Residual medium findings on x05-c05-m05-change-and-overview

Labels: autodev

[
 {
  "file": "openspec/changes/m05-daily-log-measurement-planning/design.md",
  "line": 55,
  "severity": "medium",
  "claim": "Due intakes ignore the on/off cycles the owner already stores in the protocol, so a declared off-day shows a substance as due with its dose, and no gap or question tells the owner.",
  "fix": "State in design 3.2 and in the check-off requirement that the `cycles` facet is not tied to an intervention and is not applied to due intakes. Add a gap code and EN sentence (for example `cycles_not_applied`) on /today, /intakes and the protocol form whenever the version in effect holds a cycle. Add a scenario and its slug in tasks.md, and extend Q2631 to name the facet.",
  "confirmed": true,
  "reason": "design.md:55 derives due intakes only from active day, first day and `cadence`. backend/protocols/facets.py:205-210 stores label/on_days/off_days per cycle with no intervention link, and ProtocolForm.tsx:236-259 and ProtocolDetail.tsx:220 let the owner enter and see them. A grep for cycle(s) in the M05 change has no hit. The only daily-log gap code is `no_schedule` (design.md:93), and Q2631 covers only patterns the typed schedule cannot express, without naming the facet. An 'Every day' intervention in a protocol with a 5-on/2-off cycle is therefore due on off-days with no notice. I did not confirm the quoted M05-Q4 text of the draft; the defect does not depend on it."
 },
 {
  "file": "openspec/changes/m05-daily-log-measurement-planning/design.md",
  "line": 191,
  "severity": "medium",
  "claim": "Pausing a protocol hides an already accrued safety Overdue, and the planner can then say \"Everything is on time.\"",
  "fix": "In design 6.6, do not show \"Everything is on time.\" while any analyte is `paused` with accrued overdue days. Give that case a sentence that keeps the frozen count, such as \"Paused with \u2039protocol\u203a; overdue by \u2039m\u203a days when it was paused.\" Add this to the scenario \"Overdue pauses with the protocol\" and align the example at line 233.",
  "confirmed": true,
  "reason": "design.md:82 makes reasons of a paused protocol count only for paused/no_date/done, so an overdue marker whose only dated reasons are in that protocol becomes `paused`. design.md:186 gives it only \"Paused with \u2039protocol\u203a.\", with no days. design.md:191 blocks the all-clear only for gaps, overdue, late, due and not_measured, so a second active protocol that is on time allows \"Everything is on time.\" The delta (spec.md:81-88) says accrual pauses and the count later goes on from where it stood, not that it is hidden. design.md:233 refers to \"the same count\", but the paused sentence has none."
 },
 {
  "file": "openspec/changes/m05-daily-log-measurement-planning/design.md",
  "line": 79,
  "severity": "medium",
  "claim": "The design defines a due date per reason but never defines the due date of an analyte that has several reasons, although the draws, the projected dates and the planner table all depend on it.",
  "fix": "Add to 3.5: the due date of an analyte is the earliest due date among its dated reasons whose protocol is active (for the Safety Core: when at least one protocol is active); reasons of a paused protocol give the date only when every dated reason is paused. State the tie-break for equal dates, including which interval 3.7 uses, and refer to this rule in 3.6 and 3.7. Add a scenario with two reasons, one of them paused.",
  "confirmed": true,
  "reason": "design.md:75-79 defines start and Due per reason. Line 85 sorts 'dated analytes' by due date, and line 90 uses 'the interval of the reason that gives the due date', but no line in design.md or the measurement-planning delta says which reason that is. Line 82 limits paused reasons for the status only, not for the date. A search of tasks.md, proposal.md and the overview found no such rule either. Multi-reason analytes are normal (spec.md:4 and 11-13), so status and draw date can disagree when one reason is paused, and ties leave the projection interval undefined."
 }
]

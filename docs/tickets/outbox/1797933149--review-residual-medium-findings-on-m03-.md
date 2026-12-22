# [review] Residual medium findings on m03-tgl2b2-protocol-leave-draft-versioned-edit-pag

Labels: autodev

[
 {
  "file": "frontend/src/components/ProtocolStateChange.tsx",
  "line": 49,
  "severity": "medium",
  "claim": "A captured API statement and the tick survive a draft edit that changes the interventions, so acknowledge:true can be sent for a statement the user never saw.",
  "fix": "Pass a content key (target, level, interventions) to ra.refused(res.detail, key) and ra.extras(key), or add the interventions to the reset effect's dependencies. Add a test: 400 ack, tick, draft save adds an animal-derived item, resubmit sends no acknowledge.",
  "confirmed": true,
  "reason": "The reset effect depends only on protocol.id, latest_version, level and target (line 49). Line 76 calls ra.extras() and line 83 calls ra.refused(res.detail), both without a key. extras() therefore compares \"\" === \"\" at ProtocolReasonAck.tsx:61 and always passes once the box is ticked. A draft keeps latest_version null, so an interventions-only change resets nothing. The stale tick is still sent as acknowledge:true."
 },
 {
  "file": "openspec/changes/m03-interventions-protocols/specs/protocols/spec.md",
  "line": 151,
  "severity": "medium",
  "claim": "The spec and Q1970 say the checkbox is shown up front with a fixed sentence. The code shows the checkbox only after the API's statement arrives.",
  "fix": "Reword the requirement and Q1970: the fixed sentence is shown first, and the checkbox appears only once the API's statement is shown. Do not change the code.",
  "confirmed": true,
  "reason": "Spec line 151 says the page shows the statement (a fixed sentence when the API has not given one) 'with an acknowledgment checkbox'. Q1970 (QUESTIONS.md:857) says the checkbox is shown up front. ProtocolReasonAck.tsx:124 renders the checkbox only when state.statement !== \"\", so the text and the code disagree. I did not open the test file; I took the finding's account of the test as given."
 },
 {
  "file": "frontend/src/components/ProtocolStateChange.tsx",
  "line": 84,
  "severity": "medium",
  "claim": "The alert shows and announces the API's field name ('acknowledge: <statement>') on a 400 acknowledge refusal.",
  "fix": "When res.detail starts with 'acknowledge: ', show a fixed sentence in the alert (for example t.ackNeeded) and keep the API statement only in the paragraph linked to the checkbox. Make the tests assert the exact alert text. Apply the same change in ProtocolVersionedEdit.",
  "confirmed": true,
  "reason": "refusalOf (protocols.ts:114) returns `${key}: ${message}` for field errors, and res.detail carries it. Line 84 passes saveProblem(res, t) to refuse(), which sets the role=alert text. ReasonAckFields strips the prefix only for the statement paragraph, so the alert keeps the raw 'acknowledge: ' prefix. I did not open ProtocolVersionedEdit.tsx; the finding says it does the same."
 }
]

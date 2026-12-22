# [review] Residual medium findings on m03-tgl3a-substance-catalog-page

Labels: autodev

[
 {
  "file": "frontend/src/components/ProtocolVersionedEdit.tsx",
  "line": 27,
  "severity": "medium",
  "claim": "In the versioned-edit form, changing the form content after an acknowledge refusal does not clear the captured statement, the tick or the ackNeeded alert. This breaks the spec sentence that a change of content SHALL clear them. Nothing unsafe is sent, because extras(key) drops acknowledge when the key differs.",
  "fix": "Compute the key of the current form changes, for example through an onChange callback from ProtocolForm. When it differs from the captured askedKey, call ra.reset() and clear the ackNeeded alert, as ProtocolStateChange does. Add a test: 400 ack, tick, edit a field, assert the checkbox and alert are gone and the next PATCH has no acknowledge.",
  "confirmed": true,
  "reason": "ProtocolVersionedEdit.tsx has no reset call or effect on form changes. ra.clear() runs only after a success (line 44), and ra.refused() runs only on a refusal. ProtocolStateChange.tsx:47-50 does call reset(). ProtocolReasonAck.tsx:61 shows extras() sends acknowledge only when the key matches askedKey, so the harm is a stale ticked checkbox on screen, not a wrong send."
 }
]

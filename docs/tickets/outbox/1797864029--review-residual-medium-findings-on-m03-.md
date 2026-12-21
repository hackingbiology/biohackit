# [review] Residual medium findings on m03-tgl2b1-protocol-draft-builder-pages

Labels: autodev

[
 {
  "file": "frontend/src/components/ProtocolForm.tsx",
  "line": 34,
  "severity": "medium",
  "claim": "A failed create or draft save (5xx, network error or thrown fetch) shows the \"while loading\" message, which is wrong for a save.",
  "fix": "Add a save-specific string such as saveFailed (\"Something went wrong. Nothing was saved. Try again.\"). Use it in saveProblem's fallback and in the catch block of ProtocolForm.submit.",
  "confirmed": true,
  "reason": "ProtocolForm.tsx:34 returns t.genericError and line 341 sets the same string in the catch. In protocolStrings (i18n.ts:1114), genericError reads \"Something went wrong while loading. Please try again later.\" The other forms use \"Nothing was saved\" wording (i18n.ts:571 and 720). So a failed save is described as a failed load."
 },
 {
  "file": "frontend/src/components/ProtocolForm.tsx",
  "line": 372,
  "severity": "medium",
  "claim": "The 'not chosen' level option stays offered after a level has been saved. Choosing it drops the change silently and makes the edit form's baseline wrong.",
  "fix": "Pass the last saved level to ProtocolForm and render the empty option only when that level is \"\". Alternatively, refuse a change back to \"\" in ProtocolDraftEdit. Add a test for the sequence.",
  "confirmed": true,
  "reason": "ProtocolForm.tsx:372 renders the empty option when `start.level === \"\"`. ProtocolDraftEdit.tsx:24 freezes `start` with useState, so it never updates after a save. protocol-form.ts:174 deletes an empty level from the PATCH changes. If a draft with no level is saved as 'research' and the user then picks 'not chosen' and saves, changesOf yields no level change. The page shows \"nothing changed\" while the select shows 'not chosen' and the server keeps 'research'. If the title also changed, setSaved(form) at line 36 records level \"\" as saved, so later diffs start from a wrong baseline."
 }
]

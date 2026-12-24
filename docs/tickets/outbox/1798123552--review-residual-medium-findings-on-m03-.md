# [review] Residual medium findings on m03-tgl5-substance-list-check-page

Labels: autodev

[
 {
  "file": "frontend/src/app/substances/check/page.tsx",
  "line": 150,
  "severity": "medium",
  "claim": "After a successful 'Read the list again', the pressed button is unmounted and focus goes to <body>. The re-read is also not announced.",
  "fix": "In readAgain, on success set moveOn.current = true before setExtraction(fresh), and call notice.say with a 'The list was read again.' string. Add a focus test.",
  "confirmed": true,
  "reason": "readAgain (lines 150-157) only calls setStale(false) and setExtraction(fresh). The button is rendered only while stale is true (line 255), so it unmounts. moveOn.current is not set, so the focus effect at lines 71-79 does nothing, and notice.say is never called. Focus is lost and there is no announcement."
 },
 {
  "file": "frontend/src/app/substances/check/page.tsx",
  "line": 131,
  "severity": "medium",
  "claim": "When the re-read after a decision fails, only the clicked item is updated. Other items with the same normalised name stay undecided with live controls, so a later decision can silently overwrite the shown one.",
  "fix": "Pass locked={busy || committed || stale} to CheckItem so every decide control stays locked until 'Read the list again' succeeds. Add a test with two names that normalise the same and a failing GET.",
  "confirmed": true,
  "reason": "In the fallback branch (lines 129-133) the map replaces only the item whose id equals decided.id. CheckItem gets locked={busy || committed} (line 243), so stale does not lock it and the other copies keep live controls. I did not open backend/substances/extraction.py; I took the finding's account of the backend (a decision applies to every item with the same normalised name) as given. The stale divergence in the client code is confirmed by the page code alone."
 }
]

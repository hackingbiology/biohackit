# [review] Residual medium findings on m03-tgl2a-protocol-publish-unpublish-fork-pages

Labels: autodev

[
 {
  "file": "frontend/src/components/ProtocolActions.tsx",
  "line": 333,
  "severity": "medium",
  "claim": "The publish and unpublish success status is rendered in a `<p role=\"status\">` that is remounted with its text already inside (`key={done.n}`), while focus moves to the heading in the same update. Screen readers may therefore not announce it (WCAG 4.1.3).",
  "fix": "Keep one `<p role=\"status\">` mounted for the life of the component and drop `key={done.n}`. To re-announce a repeated message, clear the text and set it again on the next tick. Alternatively, put the success text in the element that receives focus.",
  "confirmed": true,
  "reason": "I read ProtocolActions.tsx. Line 333 has `<p key={done.n} role=\"status\" aria-live=\"polite\">{done.text}</p>`. `change()` increments `done.n` on every success, so React unmounts the old element and mounts a new one that already holds the text. The `useEffect` at lines 324-326 moves focus to the `h2` in the same update. Inserting a live region with its content already inside is unreliable for announcements, and the focus move can pre-empt a polite message. The `Message` component at lines 50-60 deliberately keeps its regions mounted, so this one is inconsistent with it. The cited line is 332, but the defect is on line 333. I did not run a screen reader. The reliability claim rests on how live regions behave, and the code does not contradict it."
 }
]

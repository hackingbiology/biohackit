# [review] Residual medium findings on m04-tgg2a-therapy-catalog-pages-and-nav-fix

Labels: autodev

[
 {
  "file": "frontend/src/app/therapies/TherapyForm.tsx",
  "line": 76,
  "severity": "medium",
  "claim": "The blocked-submit message for a missing unit does not name the parameter. No unit input is marked invalid, and focus does not move (WCAG 3.3.1).",
  "fix": "Find the first parameter with an empty unit. Show a message that names it. Set aria-invalid on that unit input and add the message id to its aria-describedby. Move focus to that input.",
  "confirmed": true,
  "reason": "Line 76 does `if (values.some((v) => !v.unit)) return setProblem(t.needUnit)`, which sets one generic alert at line 230. The unit inputs at lines 214-221 have no aria-invalid, and their aria-describedby points only to the defined-unit hint. Nothing in submit() moves focus. With several parameters, the user cannot tell which unit field is empty."
 }
]

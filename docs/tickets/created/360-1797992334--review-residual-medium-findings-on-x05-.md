# [review] Residual medium findings on x05-b1b2-profile-settings-username-page

Labels: autodev

[
 {
  "file": "frontend/src/app/settings/page.tsx",
  "line": 31,
  "severity": "medium",
  "claim": "/settings shows 'not set yet' while the username is loading and when the GET fails, which can be false for a user who has a username.",
  "fix": "Track loading, loaded and failed states. Show 'not set yet' only when the API answered with username null. Otherwise show a loading text or a plain 'could not load' message. Add a failure callback to UsernameForm, and add a test where the GET returns 500.",
  "confirmed": true,
  "reason": "page.tsx:20 starts `current` as null, and line 31 renders `current ?? t.none`. UsernameForm.tsx:47 returns early when the state is falsy, so `onLoaded` is never called on failure. The text 'not set yet' therefore shows during loading and after any failed GET. I did not open username.ts to check the non-OK handling, so that part rests on the findings' own evidence. The two findings are duplicates, so I merged them into this one verdict."
 }
]

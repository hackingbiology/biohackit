# [review] Residual medium findings on x04-c1a-export-ready-client-locale-guard

Labels: autodev

[
 {
  "file": "frontend/src/lib/browser-locale.ts",
  "line": 30,
  "severity": "medium",
  "claim": "useDocumentTitle sets document.title with no cleanup, so the tab keeps the docs page title after client-side navigation to a page that sets no title of its own.",
  "fix": "Have the effect save the previous title and restore it on cleanup: `const prev = document.title; document.title = title; return () => { document.title = prev; };`. Optionally also keep an English `metadata` title in a server wrapper so the static HTML has a real title. Add a Jest test that unmounting restores the title.",
  "confirmed": true,
  "reason": "I read browser-locale.ts:30-34. The effect only assigns document.title and returns no cleanup. The hook is used on 7 pages (docs index, ai-surfaces, architecture, changelog, user-guide, api, and ecosystem). I did not check whether the other routes set their own titles, or how Next handles <title> on route changes. The finding's claim that Next will not rewrite the title is therefore unverified. Note the sibling hook useBrowserLocale in the same file already resets html lang on unmount, so a missing cleanup here is an inconsistency."
 }
]

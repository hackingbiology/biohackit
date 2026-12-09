# [review] Residual medium findings on x05-b1-v2-demo-mode-signup-closed

Labels: autodev

[
 {
  "file": "frontend/src/app/not-found.tsx",
  "line": 10,
  "severity": "medium",
  "claim": "The new 404 page is English only, so /demo outside demo mode gives IT/ZH visitors English text.",
  "fix": "Make not-found a client component that uses useBrowserLocale(), add notFound strings for en/it/zh to i18n.ts, and set lang on main.",
  "confirmed": true,
  "reason": "not-found.tsx was added in cc86a98. It hard-codes 'This page could not be found.' and does not use the locale. It is the page the no-demo-page scenario shows."
 },
 {
  "file": "frontend/src/app/demo/page.tsx",
  "line": 45,
  "severity": "medium",
  "claim": "/demo renders IT/ZH text without a lang attribute while the document stays lang=en (WCAG 3.1.2).",
  "fix": "Keep the locale in a variable and render <main lang={locale}>.",
  "confirmed": true,
  "reason": "demo/page.tsx:23 uses demoStrings[useBrowserLocale()] and the grep found no lang attribute anywhere in the file. I did not open layout.tsx to check its lang. I did not open offline/page.tsx to check the pattern the reviewer cited."
 },
 {
  "file": "backend/accounts/views.py",
  "line": 131,
  "severity": "medium",
  "claim": "Anyone who signs in with the published shared demo password can erase a demo account through EraseAccountView, or change its password, and /demo stops working for later visitors.",
  "fix": "Return 403 from EraseAccountView when BIOHACKIT_DEMO_MODE is on or request.user.is_demo. Block password and e-mail changes for is_demo users, and add pytest cases.",
  "confirmed": true,
  "reason": "views.py:130-131 runs request.user.delete() with no demo guard. The only demo checks in views.py are at lines 20 and 38. DemoPersonasView returns the shared password to anonymous visitors. I did not check the allauth password-change endpoints, so the password-change part is unverified."
 }
]

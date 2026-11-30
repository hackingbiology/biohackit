# [review] Residual medium findings on x03-d2-service-worker-offline-page

Labels: autodev

[
 {
  "file": "frontend/public/sw-routing.js",
  "line": 16,
  "severity": "medium",
  "claim": "The app shell is never pre-cached, so the scenario's THEN clause 'the app shell loads from the cache' and the task item 'pre-caches the app shell' are not met.",
  "fix": "Pre-cache the shell document ('/' or a dedicated shell route) at install, falling back from the cached page to the cached shell to /offline. Add a Jest assertion that PRECACHE_URLS contains it. Or record a spec delta or question saying that only /offline is served offline.",
  "confirmed": true,
  "reason": "PRECACHE_URLS (sw-routing.js:16-22) holds only /offline, the manifest and the icons. sw.js:67-72 caches a navigation page in PAGES_CACHE only when a fetch passes through the worker. The first visit loads before the worker controls the page, and clients.claim() (sw.js:51) only takes control afterwards. So after one visit, '/' is not cached and an offline start gets only /offline. The spec (spec.md:34) and the task both require the shell. I did not read the e2e test or docs/pwa.md, so I did not check the claim that the Playwright test passes only because the shell is missing."
 }
]

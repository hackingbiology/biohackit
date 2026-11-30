# PWA: service worker and offline page (x03 d2)

- `frontend/public/sw.js` is written by hand; no dependency. It is registered by `ServiceWorkerRegister` in production builds only.
- Routing rules live in `frontend/public/sw-routing.js`, loaded by the worker with `importScripts` and by Jest with `require` (typed in `src/lib/sw-routing.ts`).
- Install: pre-caches `/offline`, `/manifest.json` and the three icons. Activate: deletes older `biohack-*` caches.
- Navigations: network first; on failure the cached copy of that page, else `/offline`. A page is stored only if it is a plain 200 without `Cache-Control: no-store`.
- Static assets (`/_next/static/`, `/icons/`, manifest): cache-first.
- Never cached (Q503): `/api/` and `/_allauth/` paths, any non-GET request, any other origin, any request with an `Authorization` header.
- `logout()` in `src/lib/auth.ts` deletes every cache except the static one, even if the sign-out request fails. No page calls `logout()` yet (there is no sign-out control); the control must call it when added (Q676).
- At install the worker also caches the `/_next/static/` files named in the `/offline` HTML, so the offline page works with its JavaScript.
- The install banner is in normal page flow (not fixed), so it never covers a focused control.
- Install prompt (`InstallPrompt`): captures `beforeinstallprompt`; "Do not show again" sets `biohack.install-prompt-dismissed` in localStorage.
- Tests: `src/__tests__/pwa-sw.test.ts`, `pwa-install.test.tsx`, `e2e/offline.spec.ts`. `/offline` is in `e2e/routes.json`, so the mobile gate checks it.

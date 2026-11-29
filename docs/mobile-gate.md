# Mobile gate

Every frontend page must be usable on a phone (OpenSpec capability `mobile-experience`, change `x03-mobile-experience`). The mobile gate opens every route in Chromium at three widths and fails when a page does not meet that requirement.

Run it from the repository root:

```
python3 tools/mobile/mobile_gate.py [base-ref]
```

The base ref defaults to `origin/main`. The gate is the `mobile` step of `tools/autodev2/gates.sh` and the `mobile` job of `.github/workflows/ci.yml`.

## What is checked

Each route is rendered at 320, 375 and 768 CSS px wide (Q502), with Chromium's mobile emulation and touch. At each width three checks run:

| Check | Fails when | How |
|---|---|---|
| `horizontal-scroll` | the document scroll width is greater than the viewport width | `document.documentElement.scrollWidth` |
| `target-size` | a link, button or form control is smaller than 24×24 CSS px and the spacing exception of WCAG 2.2 SC 2.5.8 does not apply | axe-core rule `target-size` |
| `axe` | axe-core reports a violation | axe-core, default rule set |

The spec scenarios name horizontal scroll at 320 px and touch targets at 375 px. The gate runs all three checks at all three widths, because the requirement names all three widths (Q530).

A failure names the route, the width and the check:

```
mobile gate FAILED:
  route /labs/new, width 320, check horizontal-scroll: document scroll width 412 px is greater than the 320 px viewport
```

(The line above shows the format; `/labs/new` does not fail today.)

For every route and width the report also shows the text of the first `h1` and the number of visible targets, so a reader can see that the page was rendered and not a blank or error page. A page without a visible `h1` stops the gate.

Exit codes: `0` no finding outside the allowlist, `1` a finding outside the allowlist or an entry added to the allowlist, `2` the gate could not run.

## Routes

`frontend/e2e/routes.json` lists the routes. The Jest test `frontend/src/__tests__/mobile-routes.test.ts` fails when a `page.tsx` under `frontend/src/app` is missing from the list or the list names a route that has no page. When you add a page, add its route.

A dynamic route (`/labs/reports/[id]`) names the concrete path to open, a fixture in `frontend/e2e/fixtures/` with the API responses it needs, and a selector that must be visible once the fixture is rendered.

## What the pages show during the gate

No backend runs. The spec answers API requests in the browser:

- a request listed in the route's fixture gets the fixture response;
- every other request to `/api/` or `/_allauth/` gets `401`.

So each page is checked as a signed-out visitor first sees it, except the lab report page, which shows two results from its fixture. The fixture reuses the placeholder values of `frontend/src/__tests__/lab-report-view.test.tsx`; they are not real codes or units. States that need a click or a typed value (error messages, the import preview, a confirm dialog) are not checked (Q528).

## Allowlist

`frontend/e2e/mobile-allowlist.json` lists failures that exist today, one entry per route, width and check:

```json
[{ "route": "/labs/new", "width": 320, "check": "horizontal-scroll" }]
```

The list may only shrink. The gate compares it with the list at the merge base of the base ref and fails when the branch adds an entry. Fix the page instead. When a listed entry passes, the gate prints a line asking to remove it.

The list is empty: on 2026-11-29 no route failed a check.

## How the gate runs

Nothing is installed in the worktree or in the shared `frontend/node_modules` (Q34). The gate:

1. checks the allowlist against the base (no browser needed);
2. copies `frontend/` to a temporary directory, without `node_modules` and `.next`;
3. adds the canary page (below) to the copy;
4. runs `pnpm install --frozen-lockfile`, `playwright install --only-shell chromium`, `tsc -p e2e/tsconfig.json` and `next build` in the copy;
5. runs `playwright test`, which starts `next start` on a free port and writes one result file per route and width;
6. reads the result files, prints the report and removes the copy.

Every pnpm command gets `--config.use-node-version=20.20.2`, so pnpm downloads that Node version into its own directory and uses it for the step. The reason: on Node 18.19.1 `next build` and `next dev` both stop with `ERR_REQUIRE_ESM` (`magic-string`, required by `@tailwindcss/node`), and pnpm skips Tailwind's native binding because it declares `node >= 20`. The Dockerfile and CI already use Node 20 (Q526).

The Playwright spec and `playwright.config.ts` are excluded from `frontend/tsconfig.json`, because the shared `node_modules` does not hold Playwright. The gate type-checks them in the copy with `frontend/e2e/tsconfig.json`.

Chromium is stored in `~/.cache/ms-playwright`. In CI the job installs it with its system libraries (`playwright install --with-deps`). The CI job was written from the local run and has not run on GitHub yet.

## Canary

`frontend/e2e/fixtures/mobile-gate-canary/page.tsx` is a page with three known faults: an element 900 px wide, two 12×12 px buttons side by side, and an input without a label. It is not part of the app. The gate copies it into the scratch copy as `/mobile-gate-canary` and expects all three checks to report it at all three widths. When one does not, the gate exits `2`: a gate that cannot see a broken page proves nothing about the others.

## Tests

- `frontend/e2e/mobile.spec.ts`: the checks themselves and the canary.
- `frontend/src/__tests__/mobile-routes.test.ts`: route list, allowlist format, message format.
- `backend/tests/test_mobile_gate.py`: exit codes, the allowlist-only-shrinks rule in a real git repository, the report format. No browser is used there.

## Versions

`@playwright/test` 1.61.1 and `@axe-core/playwright` 4.13.0 are the newest releases that accept Node 18; licences and sources are in `docs/ecosystem/m00-foundations.md`.

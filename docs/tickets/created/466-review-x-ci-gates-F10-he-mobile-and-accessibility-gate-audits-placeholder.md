# [review] The mobile and accessibility gate audits placeholder states, at mobile widths in light mode only

Labels: review
Parent: #401

Part of #401

Finding `x-ci-gates-F10` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium

**Evidence**

- Every API request that the route's fixture does not list is answered with 401 (`frontend/e2e/mobile.spec.ts:49`).
- A fixture and a proof selector are required for dynamic routes only (`frontend/src/__tests__/mobile-routes.test.ts:37-49`). For the others, the proof that the page rendered is "an `h1` is visible" (`frontend/e2e/mobile.spec.ts:98-99`).
- `/today` has no fixture (`frontend/e2e/routes.json:105`). The page loads its items from the API (`frontend/src/app/today/page.tsx:84`) and shows the signed-out sentence on 401 (`:87`, `:127`). The rows that a user ticks off are never rendered in the gate. Local state: its report line reads `h1 "Today", 5 targets`.
- `/demo` has no fixture (`frontend/e2e/routes.json:43`). `fetchPersonas()` returns null on any answer that is not OK (`frontend/src/lib/demo.ts:17-21`), and the page then calls `notFound()` (`frontend/src/app/demo/page.tsx:29`). What the gate audits under the name `/demo` is the not-found page, whose `h1` is "404" (`frontend/src/app/not-found.tsx:9`).
- `docs/mobile-gate.md:51` states the principle: each page is "checked as a signed-out visitor first sees it", and states that need a click are not checked (Q528).
- The viewports are 320, 375 and 768 px with mobile emulation (`frontend/playwright.config.ts:23-27`). There is no desktop width and no dark colour scheme, although the pages carry `dark:` styles.
- The requirement also asks for "text zoomable to 200 % without loss of content" (`openspec/changes/x03-mobile-experience/specs/mobile-experience/spec.md:11`). No check does that.
- Axe on rendered data exists for a few pages only:
  - in the browser, the two protocol e2e specs (`frontend/e2e/protocols-actions.spec.ts:40-44`, `frontend/e2e/protocols-builder.spec.ts:45`);
  - in Jest, four tests (`frontend/src/__tests__/lab-report-conversion.test.tsx:277`, `lab-report-list.test.tsx:84`, `lab-completeness.test.tsx:130`, `substance-check.test.tsx:69`). jsdom has no layout, so colour contrast and target size are not checked there (`substance-check.test.tsx:67`).
  - The tests of the Today page and the demo page do not run axe.
- `openspec/changes/m00c-autodev-v2/tasks.md:18` ("Playwright e2e + axe WCAG 2.2 AA") is still open.

**Why it matters**

- Roadmap criterion 3 asks for WCAG 2.2 AA and mobile first (`docs/ROADMAP.md:14-15`).
- The Today screen is the main phone screen. Its green result covers a heading, a sentence and a link.
- The report prints the `h1` so that "a reader can see that the page was rendered" (`docs/mobile-gate.md:34`), but no reader sees it (F1) and no check reads it.

**Suggested fix**

1. Require `fixture` and `expect` for every route whose page calls the API. The simplest rule is: every route except an explicit list of static ones.
2. Let the spec fail when a request was answered by the 401 fallback on a route that is not marked as signed-out.
3. Fail when the `h1` is the one of the not-found page.
4. Add one desktop project and a dark-scheme pass for the axe check.
5. Then tick or re-scope the open m00c task.

Source: docs/audit/2026-12-27/cross/ci-gates.md

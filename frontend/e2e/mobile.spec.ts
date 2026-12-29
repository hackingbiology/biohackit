// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Mobile gate: every route in routes.json is rendered at each width of
// playwright.config.ts and checked for horizontal scroll, touch target size and
// axe-core violations. Run through tools/mobile/mobile_gate.py (docs/mobile-gate.md).

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import {
  CANARY_ROUTE,
  CHECKS,
  failureMessage,
  loadAllowlist,
  loadFixture,
  loadRoutes,
  unlisted,
  type Finding,
  type RouteEntry,
} from "./routes";

const RESULTS_DIR = process.env.MOBILE_GATE_RESULTS;
const CANARY_PRESENT = process.env.MOBILE_GATE_CANARY === "1";
const SESSION_PATH = "/_allauth/browser/v1/auth/session";
const API_PATH = /^\/(api|_allauth)\//;
const MAX_NODES_NAMED = 3;
const TARGETS = ":is(a[href], button, input, select, textarea, summary)";

/**
 * No backend runs in the gate. A fixture answers the requests it lists; every other
 * API request gets 401, so pages render their signed-out data state. The session
 * check of RequireSignIn answers "signed in" so guarded pages are rendered, not
 * redirected to /sign-in.
 */
async function stubApi(page: Page, entry: RouteEntry): Promise<void> {
  const responses = entry.fixture ? loadFixture(entry.fixture) : [];
  await page.route(
    (url) => API_PATH.test(url.pathname),
    (route) => {
      const { pathname } = new URL(route.request().url());
      if (pathname === SESSION_PATH) {
        return route.fulfill({ status: 200, json: { meta: { is_authenticated: true } } });
      }
      const match = responses.find((response) => response.pathname === pathname);
      return route.fulfill({ status: match?.status ?? 401, json: match?.body ?? {} });
    },
  );
}

async function horizontalScroll(page: Page, width: number): Promise<Finding[]> {
  const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  if (scrollWidth <= width) return [];
  const detail = `document scroll width ${scrollWidth} px is greater than the ${width} px viewport`;
  return [{ check: "horizontal-scroll", detail }];
}

function nodesOf(nodes: { target: unknown[] }[]): string {
  const named = nodes.slice(0, MAX_NODES_NAMED).map((node) => node.target.join(" "));
  const more = nodes.length > named.length ? ` and ${nodes.length - named.length} more` : "";
  return `${named.join("; ")}${more}`;
}

/** WCAG 2.2 SC 2.5.8 as axe-core implements it: 24×24 CSS px or the spacing exception. */
async function targetSize(page: Page): Promise<Finding[]> {
  const result = await new AxeBuilder({ page }).withRules(["target-size"]).analyze();
  return result.violations.map((violation) => ({
    check: "target-size",
    detail: `${violation.help}: ${nodesOf(violation.nodes)}`,
  }));
}

/** axe-core with its default rule set (target-size is off by default and checked above). */
async function axe(page: Page): Promise<Finding[]> {
  const result = await new AxeBuilder({ page }).analyze();
  return result.violations.map((violation) => ({
    check: "axe",
    detail: `${violation.id} (${violation.impact ?? "no impact given"}): ${violation.help}: ${nodesOf(violation.nodes)}`,
  }));
}

interface Audit {
  /** Text of the first h1 and number of visible targets: proof that the page rendered. */
  heading: string;
  targets: number;
  findings: Finding[];
}

async function audit(page: Page, entry: RouteEntry, width: number): Promise<Audit> {
  const where = `route ${entry.route}, width ${width}`;
  await stubApi(page, entry);
  const response = await page.goto(entry.path, { waitUntil: "networkidle" });
  expect(response?.status(), `${where}: HTTP status`).toBe(200);
  if (entry.expect) await expect(page.locator(entry.expect).first(), where).toBeVisible();
  const heading = page.locator("h1").first();
  await expect(heading, `${where}: the page shows no h1`).toBeVisible();
  const findings = [
    ...(await horizontalScroll(page, width)),
    ...(await targetSize(page)),
    ...(await axe(page)),
  ];
  return {
    heading: (await heading.innerText()).trim(),
    targets: await page.locator(`${TARGETS}:visible`).count(),
    findings,
  };
}

function record(route: string, width: number, result: Audit): void {
  if (!RESULTS_DIR) return;
  mkdirSync(RESULTS_DIR, { recursive: true });
  const name = `${encodeURIComponent(route)}@${width}.json`;
  writeFileSync(join(RESULTS_DIR, name), JSON.stringify({ route, width, ...result }));
}

function widthOf(page: Page): number {
  const size = page.viewportSize();
  if (!size) throw new Error("the project sets no viewport");
  return size.width;
}

const allowlist = loadAllowlist();

for (const entry of loadRoutes()) {
  // scenario: mobile-experience::no-horizontal-scroll-at-320-px
  // scenario: mobile-experience::touch-targets-meet-the-minimum-size
  test(`${entry.route} has no mobile finding outside the allowlist`, async ({ page }) => {
    const width = widthOf(page);
    const result = await audit(page, entry, width);
    record(entry.route, width, result);
    const { findings } = result;
    const failures = unlisted(entry.route, width, findings, allowlist).map((finding) =>
      failureMessage(entry.route, width, finding),
    );
    expect(failures, failures.join("\n")).toEqual([]);
  });
}

// scenario: mobile-experience::no-horizontal-scroll-at-320-px
test("the bottom nav stays on one row and is no taller than the space the layout reserves", async ({ page }) => {
  const entry = loadRoutes().find((candidate) => candidate.route === "/more");
  expect(entry, "routes.json lists /more").toBeDefined();
  await stubApi(page, entry as RouteEntry);
  await page.goto("/more", { waitUntil: "networkidle" });
  const measured = await page.evaluate(() => {
    const nav = Array.from(document.querySelectorAll("nav")).find((n) => getComputedStyle(n).position === "fixed");
    const items = Array.from(nav?.querySelectorAll("li") ?? []);
    return {
      count: items.length,
      tops: items.map((li) => (li as HTMLElement).offsetTop),
      navHeight: nav?.getBoundingClientRect().height ?? 0,
      reserved: parseFloat(getComputedStyle(document.body).paddingBottom),
    };
  });
  expect(measured.count).toBeGreaterThanOrEqual(2);
  expect(new Set(measured.tops).size, "every nav item is on the same row").toBe(1);
  expect(measured.navHeight, "nav height fits the bottom padding of the body").toBeLessThanOrEqual(measured.reserved);
});

// scenario: mobile-experience::mobile-gate-blocks-a-page-that-fails
test("the canary page fails every check, named by route, width and check", async ({ page }) => {
  test.skip(!CANARY_PRESENT, "the canary page exists only in the scratch copy of mobile_gate.py");
  const width = widthOf(page);
  const entry = { route: CANARY_ROUTE, path: CANARY_ROUTE };
  const result = await audit(page, entry, width);
  record(CANARY_ROUTE, width, result);
  const { findings } = result;
  for (const check of CHECKS) {
    const finding = findings.find((candidate) => candidate.check === check);
    expect(finding, `canary at ${width} px is not caught by ${check}`).toBeDefined();
    expect(failureMessage(CANARY_ROUTE, width, finding as Finding)).toContain(
      `route ${CANARY_ROUTE}, width ${width}, check ${check}`,
    );
  }
  expect(unlisted(CANARY_ROUTE, width, findings, allowlist)).toEqual(findings);
});

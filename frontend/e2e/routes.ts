// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Route list, allowlist and message format of the mobile gate (docs/mobile-gate.md).
// No Playwright import here, so Jest and the main type-check can load this file.

import { readdirSync, readFileSync } from "fs";
import { join } from "path";

export const WIDTHS = [320, 375, 768] as const;
export const CHECKS = ["horizontal-scroll", "target-size", "axe"] as const;
export type Check = (typeof CHECKS)[number];

/** Page with known faults that the gate adds to its scratch copy to prove it can fail. */
export const CANARY_ROUTE = "/mobile-gate-canary";

export interface RouteEntry {
  /** Route as the app router names it, e.g. `/labs/reports/[id]`. */
  route: string;
  /** URL path the gate opens; a dynamic route names a concrete one. */
  path: string;
  /** File in e2e/fixtures with the API responses a dynamic route needs. */
  fixture?: string;
  /** Selector that must be visible, proving that the fixture was rendered. */
  expect?: string;
}

export interface AllowlistEntry {
  route: string;
  width: number;
  check: Check;
}

export interface Finding {
  check: Check;
  detail: string;
}

export interface FixtureResponse {
  pathname: string;
  status: number;
  body: unknown;
}

const E2E_DIR = __dirname;
const PAGE_FILE = "page.tsx";

function readJson<T>(...parts: string[]): T {
  return JSON.parse(readFileSync(join(E2E_DIR, ...parts), "utf8")) as T;
}

/** `(auth)/sign-in/page.tsx` -> `/sign-in`: route groups do not appear in the URL. */
export function routeOf(pageFile: string): string {
  const segments = pageFile
    .split("/")
    .slice(0, -1)
    .filter((segment) => !/^\(.*\)$/.test(segment));
  return `/${segments.join("/")}`;
}

function pageFiles(dir: string, prefix = ""): string[] {
  return readdirSync(join(dir, prefix), { withFileTypes: true }).flatMap((item) => {
    const relative = prefix ? `${prefix}/${item.name}` : item.name;
    if (item.isDirectory()) return pageFiles(dir, relative);
    return item.name === PAGE_FILE ? [relative] : [];
  });
}

/** Every route that has a page.tsx under the given app directory, sorted. */
export function discoverRoutes(appDir: string): string[] {
  return pageFiles(appDir).map(routeOf).sort();
}

export function loadRoutes(): RouteEntry[] {
  return readJson<RouteEntry[]>("routes.json");
}

export function loadAllowlist(): AllowlistEntry[] {
  return readJson<AllowlistEntry[]>("mobile-allowlist.json");
}

export function loadFixture(name: string): FixtureResponse[] {
  return readJson<{ responses: FixtureResponse[] }>("fixtures", name).responses;
}

/** Findings of one route at one width that the allowlist does not cover. */
export function unlisted(
  route: string,
  width: number,
  findings: Finding[],
  allowlist: AllowlistEntry[],
): Finding[] {
  return findings.filter(
    (finding) =>
      !allowlist.some(
        (entry) =>
          entry.route === route && entry.width === width && entry.check === finding.check,
      ),
  );
}

/** One failure, naming the route, the width and the check. */
export function failureMessage(route: string, width: number, finding: Finding): string {
  return `route ${route}, width ${width}, check ${finding.check}: ${finding.detail}`;
}

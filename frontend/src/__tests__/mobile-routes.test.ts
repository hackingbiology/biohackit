// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { describe, expect, it } from "@jest/globals";
import { existsSync } from "fs";
import { join } from "path";
import {
  CANARY_ROUTE,
  CHECKS,
  WIDTHS,
  discoverRoutes,
  failureMessage,
  loadAllowlist,
  loadFixture,
  loadRoutes,
  routeOf,
  unlisted,
  type AllowlistEntry,
  type Finding,
} from "../../e2e/routes";

const frontend = join(__dirname, "..", "..");
const pages = discoverRoutes(join(frontend, "src", "app"));
const listed = loadRoutes();

describe("mobile gate route list", () => {
  it("strips route groups and keeps dynamic segments", () => {
    expect(routeOf("page.tsx")).toBe("/");
    expect(routeOf("(auth)/sign-in/page.tsx")).toBe("/sign-in");
    expect(routeOf("labs/reports/[id]/page.tsx")).toBe("/labs/reports/[id]");
  });

  // scenario: mobile-experience::mobile-gate-blocks-a-page-that-fails
  it("lists every page.tsx of the app, and nothing else", () => {
    expect(pages.length).toBeGreaterThan(0);
    expect(listed.map((entry) => entry.route).sort()).toEqual(pages);
  });

  it("opens a concrete path for each route, with a fixture for a dynamic one", () => {
    for (const entry of listed) {
      expect(entry.path).not.toMatch(/[[\]()]/);
      if (!entry.route.includes("[")) {
        expect(entry.path.split("?")[0]).toBe(entry.route);
        continue;
      }
      const shape = entry.route.replace(/\[[^\]]+\]/g, "[^/]+");
      expect(entry.path).toMatch(new RegExp(`^${shape}(\\?.*)?$`));
      expect(entry.expect).toBeTruthy();
      expect(loadFixture(entry.fixture ?? "").length).toBeGreaterThan(0);
    }
  });

  it("keeps the canary page out of the app", () => {
    expect(pages).not.toContain(CANARY_ROUTE);
    const canary = join(frontend, "e2e", "fixtures", CANARY_ROUTE.slice(1), "page.tsx");
    expect(existsSync(canary)).toBe(true);
  });
});

describe("mobile gate allowlist", () => {
  it("names only known routes, widths and checks", () => {
    for (const entry of loadAllowlist()) {
      expect(Object.keys(entry).sort()).toEqual(["check", "route", "width"]);
      expect(pages).toContain(entry.route);
      expect(WIDTHS).toContain(entry.width);
      expect(CHECKS).toContain(entry.check);
    }
  });

  // scenario: mobile-experience::mobile-gate-blocks-a-page-that-fails
  it("covers a finding only for the same route, width and check", () => {
    const scroll: Finding = { check: "horizontal-scroll", detail: "wide" };
    const axe: Finding = { check: "axe", detail: "label" };
    const allow: AllowlistEntry[] = [{ route: "/a", width: 320, check: "axe" }];
    expect(unlisted("/a", 320, [scroll, axe], allow)).toEqual([scroll]);
    expect(unlisted("/a", 375, [axe], allow)).toEqual([axe]);
    expect(unlisted("/b", 320, [axe], allow)).toEqual([axe]);
    expect(failureMessage("/a", 320, scroll)).toBe(
      "route /a, width 320, check horizontal-scroll: wide",
    );
  });
});

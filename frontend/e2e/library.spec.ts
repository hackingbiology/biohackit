// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// The library detail /library/protocol?id=7 with a full protocol, signed in and signed out:
// axe, target size and horizontal scroll at each gate width, with no backend. The mobile
// gate itself opens /library/protocol without an id (routes.json keeps static paths bare).

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { loadFixture } from "./routes";

const SESSION_PATH = "/_allauth/browser/v1/auth/session";

async function open(page: Page, signedIn: boolean, posts: string[]): Promise<void> {
  const responses = loadFixture("library.json");
  await page.route(
    (url) => /^\/(api|_allauth)\//.test(url.pathname),
    (route) => {
      const { pathname } = new URL(route.request().url());
      if (pathname === SESSION_PATH) {
        return signedIn
          ? route.fulfill({ status: 200, json: { meta: { is_authenticated: true } } })
          : route.fulfill({ status: 401, json: { meta: { is_authenticated: false } } });
      }
      if (route.request().method() === "POST") posts.push(pathname);
      const match = responses.find((r) => r.pathname === pathname);
      return route.fulfill({ status: match?.status ?? 401, json: match?.body ?? {} });
    },
  );
  await page.goto("/library/protocol?id=7", { waitUntil: "networkidle" });
  await expect(page.getByRole("heading", { level: 1, name: "Placeholder library protocol A" })).toBeVisible();
}

async function noFindings(page: Page): Promise<void> {
  const size = await new AxeBuilder({ page }).withRules(["target-size"]).analyze();
  const all = await new AxeBuilder({ page }).analyze();
  expect([...size.violations, ...all.violations].map((v) => v.id)).toEqual([]);
  const width = page.viewportSize()?.width ?? 0;
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
}

// scenario: protocols::the-library-detail-shows-only-public-items-and-lineage
// scenario: protocols::research-level-protocol-is-labelled
test("the library detail shows the public items and the lineage, with no violations", async ({ page }) => {
  await open(page, true, []);
  await expect(page.getByText("Research level (experimental)")).toBeVisible();
  await expect(page.getByRole("link", { name: "Copied from library protocol 8, version 1" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Copy as my draft" })).toBeVisible();
  await noFindings(page);
});

// scenario: protocols::an-anonymous-visitor-is-asked-to-sign-in-to-fork
test("a signed-out visitor sees the sign-in link instead of the copy button, with no violations", async ({ page }) => {
  const posts: string[] = [];
  await open(page, false, posts);
  await expect(page.getByRole("link", { name: "Sign in to copy" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Copy as my draft" })).toHaveCount(0);
  expect(posts).toEqual([]);
  await noFindings(page);
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// From an entry of the catalog to its old version and to a new protocol draft, at each gate
// width and with no backend. The mobile gate itself opens both pages without a query.

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Locator, type Page } from "@playwright/test";
import { loadFixture } from "./routes";

const SESSION_PATH = "/_allauth/browser/v1/auth/session";
const MIN_HEIGHT = 44;

async function serve(page: Page, writes: string[]): Promise<void> {
  const responses = loadFixture("catalog-entry.json");
  await page.route(
    (url) => /^\/(api|_allauth)\//.test(url.pathname),
    (route) => {
      const { pathname } = new URL(route.request().url());
      if (pathname === SESSION_PATH) {
        return route.fulfill({ status: 200, json: { meta: { is_authenticated: true } } });
      }
      if (route.request().method() !== "GET") writes.push(pathname);
      const match = responses.find((r) => r.pathname === pathname);
      return route.fulfill({ status: match?.status ?? 401, json: match?.body ?? {} });
    },
  );
}

async function noFindings(page: Page): Promise<void> {
  const size = await new AxeBuilder({ page }).withRules(["target-size"]).analyze();
  const all = await new AxeBuilder({ page }).analyze();
  expect([...size.violations, ...all.violations].map((v) => v.id)).toEqual([]);
  const width = page.viewportSize()?.width ?? 0;
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
}

async function highEnough(controls: Locator): Promise<void> {
  const found = await controls.all();
  expect(found.length).toBeGreaterThan(0);
  for (const control of found) {
    expect((await control.boundingBox())?.height ?? 0).toBeGreaterThanOrEqual(MIN_HEIGHT);
  }
}

// scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
// scenario: evidence-catalog::codes-carry-their-source-and-date
test("the history opens the old version, which leads back to the current one", async ({ page }) => {
  await serve(page, []);
  await page.goto("/catalog/placeholder-a", { waitUntil: "networkidle" });
  const history = page.getByRole("region", { name: "History" });
  await highEnough(history.getByRole("link"));
  await highEnough(page.getByRole("region", { name: "Codes" }).getByRole("link"));
  await highEnough(page.getByRole("link", { name: "Add to a protocol" }));

  await history.getByRole("link", { name: /^Version 1:/ }).click();
  await expect(page.getByText("This is an old version of this review, of 2025-12-02.")).toBeVisible();
  await expect(page.getByText("An invented older conclusion.")).toBeVisible();
  await expect(page).toHaveURL(/\/catalog\/placeholder-a\?version=1$/);
  await noFindings(page);
  const back = page.getByRole("link", { name: "Open the current version" });
  await highEnough(back);
  await back.click();
  await expect(page.getByText("An invented older conclusion.")).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Conclusion" })).toBeVisible();
});

// scenario: evidence-catalog::an-entry-starts-a-protocol-draft
test("'Add to a protocol' opens a form with only the name, and saves nothing", async ({ page }) => {
  const writes: string[] = [];
  await serve(page, writes);
  await page.goto("/catalog/placeholder-a", { waitUntil: "networkidle" });
  await page.getByRole("link", { name: "Add to a protocol" }).click();
  await expect(page).toHaveURL(/\/protocols\/new\?entry=placeholder-a$/);
  const row = page.getByRole("group", { name: "Intervention 1" });
  await expect(row.locator("#pb-iv-0-name")).toHaveValue("Placeholder A");
  for (const field of ["amount", "unit", "schedule"]) {
    await expect(row.locator(`#pb-iv-0-${field}`)).toHaveValue("");
  }
  expect(writes).toEqual([]);
  await noFindings(page);
});

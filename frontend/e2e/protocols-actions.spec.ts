// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Owner actions on /protocols/9 (publish, unpublish, fork) in each state, with axe
// and no backend: the fixture answers the reads, this file answers the three POSTs.

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { loadFixture } from "./routes";

const SESSION_PATH = "/_allauth/browser/v1/auth/session";
const ACTIONS = /^\/api\/protocols\/9\/(publish|unpublish|fork)\/$/;

async function open(page: Page, published: boolean, posts: string[]): Promise<void> {
  const responses = loadFixture("protocols.json");
  await page.route(
    (url) => /^\/(api|_allauth)\//.test(url.pathname),
    (route) => {
      const { pathname } = new URL(route.request().url());
      if (pathname === SESSION_PATH) {
        return route.fulfill({ status: 200, json: { meta: { is_authenticated: true } } });
      }
      if (ACTIONS.test(pathname)) {
        posts.push(pathname);
        return route.fulfill({ status: 400, json: { reason: "Give a reason." } });
      }
      const match = responses.find((r) => r.pathname === pathname);
      if (match && pathname === "/api/protocols/9/") {
        return route.fulfill({ status: 200, json: { ...(match.body as object), published } });
      }
      return route.fulfill({ status: match?.status ?? 401, json: match?.body ?? {} });
    },
  );
  await page.goto("/protocols/9");
  await expect(page.getByRole("heading", { name: "Sharing" })).toBeVisible();
}

async function noViolations(page: Page): Promise<void> {
  const result = await new AxeBuilder({ page }).withRules(["target-size"]).analyze();
  const all = await new AxeBuilder({ page }).analyze();
  expect([...result.violations, ...all.violations].map((v) => v.id)).toEqual([]);
}

// scenario: protocols::publishing-needs-a-reason
test("publishing without a reason sends no request and links the error to the field", async ({ page }) => {
  const posts: string[] = [];
  await open(page, false, posts);
  await page.getByRole("button", { name: "Publish", exact: true }).click();
  const field = page.locator("#publish-reason");
  await expect(page.getByRole("alert").filter({ hasText: "Please give a reason." })).toBeVisible();
  await expect(field).toBeFocused();
  const describedBy = (await field.getAttribute("aria-describedby")) ?? "";
  expect(describedBy.split(" ")).toContain("publish-error");
  expect(posts).toEqual([]);
  await expect(page.getByRole("button", { name: "Copy as my draft" })).toHaveCount(0);
  await noViolations(page);
});

// scenario: protocols::unpublishing-needs-a-reason
test("unpublishing without a reason sends no request and links the error to the field", async ({ page }) => {
  const posts: string[] = [];
  await open(page, true, posts);
  await page.getByRole("button", { name: "Unpublish", exact: true }).click();
  const field = page.locator("#unpublish-reason");
  await expect(page.locator("#unpublish-error")).toHaveText("Please give a reason.");
  await expect(field).toBeFocused();
  expect(((await field.getAttribute("aria-describedby")) ?? "").split(" ")).toContain("unpublish-error");
  expect(posts).toEqual([]);
  await noViolations(page);
});

// scenario: protocols::an-api-refusal-is-shown-in-plain-language
test("an API refusal is shown as the API gave it, with no violations", async ({ page }) => {
  const posts: string[] = [];
  await open(page, true, posts);
  await page.locator("#publish-reason").fill("placeholder reason");
  await page.getByRole("button", { name: "Publish", exact: true }).click();
  await expect(page.locator("#publish-error")).toHaveText("reason: Give a reason.");
  expect(posts).toEqual(["/api/protocols/9/publish/"]);
  await noViolations(page);
});

// scenario: protocols::a-published-protocol-can-be-forked
test("a published protocol shows the fork action, with no violations", async ({ page }) => {
  await open(page, true, []);
  await expect(page.getByRole("button", { name: "Copy as my draft" })).toBeVisible();
  await noViolations(page);
});

// scenario: protocols::an-api-refusal-is-shown-in-plain-language
test("the refusal message keeps its contrast with the dark colour scheme", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await open(page, true, []);
  await page.locator("#publish-reason").fill("placeholder reason");
  await page.getByRole("button", { name: "Publish", exact: true }).click();
  await expect(page.locator("#publish-error")).toHaveText("reason: Give a reason.");
  await noViolations(page);
});

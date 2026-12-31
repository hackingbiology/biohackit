// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// From paste to undo, without a backend.

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { loadFixture } from "./routes";

const [list, one] = loadFixture("drafts.json").map((r) => r.body);
const draft = one as { lines: { id: number }[] };
const [confirmed_at, undo_until] = [0, 24].map((h) => new Date(Date.now() + h * 3_600_000).toISOString());
const confirmation = { id: 3, confirmed_at, undo_until };
const saved = { ...draft, lines: draft.lines.map((l) => (l.id === 6 ? { ...l, confirmation } : l)) };

async function noProblem(page: Page): Promise<void> {
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map((v) => v.id)).toEqual([]);
  for (const target of await page.locator("main").locator("a, button, label:has(input)").all()) {
    expect((await target.boundingBox())?.height).toBeGreaterThanOrEqual(44);
  }
}

// scenario: agent-access::a-pasted-block-opens-the-page-to-check-it
// scenario: agent-access::the-page-confirms-only-the-lines-the-person-ticked
test("a pasted text is checked, one result is saved, and the save is undone", async ({ page }) => {
  const posts: unknown[] = [];
  await page.route(/\/(api|_allauth)\//, (route) => {
    const path = new URL(route.request().url()).pathname;
    const post = route.request().method() === "POST";
    if (post) posts.push(route.request().postDataJSON());
    if (path.startsWith("/_allauth/")) return route.fulfill({ json: { meta: { is_authenticated: true } } });
    if (!path.startsWith("/api/drafts/")) return route.fulfill({ status: 401, json: {} });
    if (path.endsWith("/confirm/")) return route.fulfill({ status: 201, json: { draft: saved } });
    if (path.endsWith("/undo/")) return route.fulfill({ json: { lab_reports: [9], draft } });
    return route.fulfill({ json: path === "/api/drafts/" && !post ? list : draft });
  });
  await page.goto("/start");
  await page.getByRole("link", { name: "Paste from your AI" }).click();
  await page.getByLabel("Text from your AI").fill("```json\n{}\n```");
  await noProblem(page);
  await page.getByRole("button", { name: "Check the text" }).click();
  await page.getByLabel("Choose Marker B").check();
  await page.getByRole("button", { name: "Save the chosen results (1)" }).click();
  await expect(page.getByRole("status")).toHaveText("Saved in your record.");
  await noProblem(page);
  await page.getByRole("button", { name: "Undo this save" }).click();
  await expect(page.getByLabel("Choose Marker B")).not.toBeChecked();
  expect(posts).toEqual([{ block: "{}" }, { version: 3, lines: [6] }, null]);
});

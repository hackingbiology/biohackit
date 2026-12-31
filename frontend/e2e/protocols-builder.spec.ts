// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Draft builder: /protocols/new and the in-place edit on /protocols/9, with axe and no
// backend. The fixture answers the reads; this file answers POST and PATCH.

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { loadFixture } from "./routes";

const SESSION_PATH = "/_allauth/browser/v1/auth/session";

interface Write {
  method: string;
  path: string;
  body: unknown;
}

async function serve(page: Page, state: string, writes: Write[], answer: { status: number; json: object }) {
  const responses = loadFixture("protocols.json");
  await page.route(
    (url) => /^\/(api|_allauth)\//.test(url.pathname),
    (route) => {
      const request = route.request();
      const { pathname } = new URL(request.url());
      if (pathname === SESSION_PATH) {
        return route.fulfill({ status: 200, json: { meta: { is_authenticated: true } } });
      }
      if (request.method() === "POST" || request.method() === "PATCH") {
        writes.push({ method: request.method(), path: pathname, body: request.postDataJSON() });
        return route.fulfill(answer);
      }
      const match = responses.find((r) => r.pathname === pathname);
      if (match && pathname === "/api/protocols/9/") {
        return route.fulfill({ status: 200, json: { ...(match.body as object), state, published: false } });
      }
      return route.fulfill({ status: match?.status ?? 401, json: match?.body ?? {} });
    },
  );
}

async function noViolations(page: Page): Promise<void> {
  const result = await new AxeBuilder({ page }).analyze();
  expect(result.violations.map((v) => v.id)).toEqual([]);
}

// scenario: protocols::a-new-draft-is-created-from-the-builder
test("an empty title sends nothing and links the message to the field, with no violations", async ({ page }) => {
  const writes: Write[] = [];
  await serve(page, "draft", writes, { status: 400, json: {} });
  await page.goto("/protocols/new");
  await page.getByRole("button", { name: "Add an intervention" }).click();
  await page.getByRole("button", { name: "Create draft" }).click();
  const title = page.getByLabel("Title (required)");
  await expect(page.getByRole("alert").filter({ hasText: "Please give the protocol a title." })).toBeVisible();
  await expect(title).toBeFocused();
  expect(((await title.getAttribute("aria-describedby")) ?? "").split(" ")).toContain("pb-alert");
  expect(writes).toEqual([]);
  await noViolations(page);
});

// scenario: protocols::builder-shows-an-api-refusal-in-plain-language
test("a refused create shows the API message as an alert", async ({ page }) => {
  const writes: Write[] = [];
  await serve(page, "draft", writes, { status: 400, json: { level: "Not a valid choice." } });
  await page.goto("/protocols/new");
  await page.getByLabel("Title (required)").fill("Placeholder draft");
  await page.getByRole("button", { name: "Create draft" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "level: Not a valid choice." })).toBeVisible();
  expect(writes).toHaveLength(1);
  expect(writes[0].body).toEqual({ title: "Placeholder draft" });
  await noViolations(page);
});

// scenario: protocols::a-draft-is-edited-in-place-without-a-reason
test("a draft is edited in place with only the changed field and the missing list is shown", async ({ page }) => {
  const writes: Write[] = [];
  const saved = {
    id: 9,
    title: "Placeholder renamed",
    state: "draft",
    origin: "community",
    level: "",
    in_effect_since: null,
    tracked_since: "2026-01-02",
    history: "analytic",
    lineage_note: "",
    interventions: [],
    cycles: [],
    measures: [],
    goals: [],
    latest_version: null,
    published: false,
    missing: ["Placeholder missing item."],
  };
  await serve(page, "draft", writes, { status: 200, json: saved });
  await page.goto("/protocols/9");
  const title = page.getByLabel("Title (required)");
  await title.fill("Placeholder renamed");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Draft saved.")).toBeVisible();
  await expect(page.getByText("Placeholder missing item.")).toBeVisible();
  expect(writes).toEqual([{ method: "PATCH", path: "/api/protocols/9/", body: { title: "Placeholder renamed" } }]);
  await noViolations(page);
});

// scenario: protocols::a-saved-draft-is-editable-in-place
test("no edit form is offered once the protocol has left draft", async ({ page }) => {
  await serve(page, "active", [], { status: 400, json: {} });
  await page.goto("/protocols/9");
  await expect(page.getByRole("heading", { name: "Sharing" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Edit this draft" })).toHaveCount(0);
});

// scenario: daily-log-and-adherence::schedule-saved-with-the-protocol
test("an interval out of range is refused beside its field, then the schedule is saved with the reason", async ({ page }) => {
  const writes: Write[] = [];
  await serve(page, "active", writes, { status: 400, json: { detail: "Placeholder refusal." } });
  await page.goto("/protocols/9");
  await page.locator("#ver-reason").fill("placeholder reason");
  const every = page.locator("#pb-iv-1-every");
  await every.fill("367");
  await page.getByRole("button", { name: "Save as a new version" }).click();
  await expect(page.locator("#pb-iv-1-every-error")).toHaveText("Give a whole number of days, 1 to 366.");
  await expect(every).toBeFocused();
  expect(writes).toEqual([]);
  await noViolations(page);

  await every.fill("3");
  await page.locator("#pb-iv-1-first-day").fill("2026-01-05");
  await page.getByRole("button", { name: "Save as a new version" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Placeholder refusal." })).toBeVisible();
  expect(writes).toHaveLength(1);
  const body = writes[0].body as { reason: string; interventions: Record<string, unknown>[] };
  expect(body.reason).toBe("placeholder reason");
  expect(body.interventions[1]).toMatchObject({
    schedule: "placeholder schedule text",
    cadence: { mode: "interval", times_per_day: 1, days_of_week: null, interval_days: 3 },
    cadence_start: "2026-01-05",
  });
  const small = await page
    .locator("select[id^='pb-'], input[id^='pb-']:not([type='checkbox']), label:has(> input[id^='pb-'][type='checkbox'])")
    .evaluateAll((nodes) => nodes.filter((node) => node.getBoundingClientRect().height < 44).map((node) => node.id));
  expect(small).toEqual([]);
});

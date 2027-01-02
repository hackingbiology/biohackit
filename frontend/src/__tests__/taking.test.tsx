// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// The page reads the invented answer of the mobile gate, which backend/tests/test_taking.py checks against the contract.
import { beforeEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import axe from "axe-core";
import { readFileSync } from "fs";
import { join } from "path";
import TodayPage from "@/app/today/page";
import { ProtocolList } from "@/components/ProtocolList";
import { TakingList } from "@/components/TakingList";
import type { Locale } from "@/lib/i18n";
import type { Taking } from "@/lib/taking";
import { takingStrings } from "@/lib/taking-strings";
import { localDate } from "@/lib/today";
import { loadFixture } from "../../e2e/routes";

const CONTRACT = JSON.parse(readFileSync(join(__dirname, "../../../openspec/contracts/m03/api.json"), "utf8"));
const EXAMPLE = loadFixture("taking.json")[0].body as Taking;
const NOTHING: Taking = { date: "2026-03-02", in_use: [], paused: [], totals: [], not_counted: [] };
const LOCALES: Locale[] = ["en", "it", "zh"];
const t = takingStrings.en;

type Reply = [status: number, body?: unknown];
let asked: string[];

/** Gives the answers in order, the last one again and again. Status 0: the server is not reached. */
function server(...replies: Reply[]) {
  asked = [];
  global.fetch = jest.fn(async (url: string) => {
    asked.push(url);
    const [status, body] = (replies.length > 1 ? replies.shift() : replies[0]) as Reply;
    if (status === 0) throw new TypeError("offline");
    return { ok: status === 200, status, json: async () => body };
  }) as unknown as typeof fetch;
}

const speak = (language: string) => jest.spyOn(window.navigator, "languages", "get").mockReturnValue([language]);

async function open(taking: Taking, locale: Locale = "en") {
  speak(locale);
  server([200, taking]);
  const view = render(<TakingList />);
  await screen.findByRole("heading", { level: 2, name: takingStrings[locale].inUse });
  return view;
}

async function expectAccessible(container: HTMLElement) {
  const { violations } = await axe.run(container);
  expect(violations.map((v) => v.id)).toEqual([]);
}

const section = (name: string) => screen.getByRole("region", { name });
const card = (area: HTMLElement, name: string) =>
  within(area).getByRole("heading", { level: 3, name }).closest("li") as HTMLElement;
const href = (area: HTMLElement, name: string) => within(area).getByRole("link", { name }).getAttribute("href");

beforeEach(() => {
  jest.restoreAllMocks();
  speak("en");
});

// scenario: protocols::everything-in-use-is-on-one-page
test("each item in use has its dose, rhythm, first day and links", async () => {
  await open(EXAMPLE);
  expect(asked).toHaveLength(1);
  expect(new URL(asked[0]).pathname + new URL(asked[0]).search).toBe(`/api/protocols/taking/?date=${localDate()}`);
  const inUse = section(t.inUse);
  expect(within(inUse).getAllByRole("heading", { level: 3 })).toHaveLength(EXAMPLE.in_use.length);
  const first = card(inUse, "Item A");
  for (const words of ["2.50 mg", "Every day, 2 times a day", "with breakfast", "5 Jan 2026"]) {
    expect(within(first).getByText(words)).toBeInTheDocument();
  }
  expect(href(first, "Protocol: Protocol P")).toBe("/protocols/1");
  expect(href(first, "Product: Product A")).toBe("/products");
  expect(href(first, "Catalog: Placeholder A")).toBe("/catalog/placeholder-a");
  expect(first).toHaveTextContent("Placeholder B (no longer published by its source)");
});

test("each rhythm has its words, and a dose per body weight gets no amount", async () => {
  await open(EXAMPLE);
  const inUse = section(t.inUse);
  const second = card(inUse, "Item B");
  expect(second).toHaveTextContent("Every 3 days");
  expect(second).toHaveTextContent("1 mg/kg, per body weight. We do not work out an amount for you.");
  const third = card(inUse, EXAMPLE.in_use[2].name);
  expect(third).toHaveTextContent("On Monday, Thursday");
  expect(third).toHaveTextContent("Not given");
  expect(third).toHaveTextContent("No product linked");
  expect(card(inUse, "Item D")).toHaveTextContent("Only when needed");
  expect(card(inUse, "Item F")).toHaveTextContent(/Every day(?!,)/);
});

test.each(LOCALES)("without a typed rhythm: the person's own words alone, or not given (%s)", async (locale) => {
  const words = takingStrings[locale];
  const own = EXAMPLE.in_use[4];
  await open({ ...NOTHING, in_use: [own, { ...own, position: 9, name: "Item N", schedule: "" }] }, locale);
  const spoken = card(section(words.inUse), "Item E");
  expect(within(spoken).queryByText(words.rhythm)).toBeNull();
  expect(within(spoken).getByText(words.ownWords).nextSibling).toHaveTextContent("some evenings");
  const silent = card(section(words.inUse), "Item N");
  expect(within(silent).getByText(words.rhythm).nextSibling).toHaveTextContent(words.noRhythm);
  expect(within(silent).queryByText(words.ownWords)).toBeNull();
});

test("what has not started shows the first day that the person gave", async () => {
  await open(EXAMPLE);
  expect(card(section(t.inUse), "Item G")).toHaveTextContent("9 Mar 2026");
});

// scenario: protocols::a-paused-item-is-listed-apart-and-not-counted
test("what is paused is apart from what is in use, and says that it is not counted", async () => {
  await open(EXAMPLE);
  const paused = section(t.paused);
  expect(card(paused, "Item P")).toBeInTheDocument();
  expect(paused).toHaveTextContent(t.pausedNote);
  expect(within(section(t.inUse)).queryByText("Item P")).toBeNull();
  expect(section(t.total)).not.toHaveTextContent("Product P");
});

// scenario: protocols::the-total-a-day-adds-only-equal-units
test("a total shows its parts, and two units stay two amounts", async () => {
  await open(EXAMPLE);
  const total = section(t.total);
  expect(total).toHaveTextContent(t.totalNote);
  const a = card(total, "Substance A");
  expect(within(a).getByText("5.3 mg")).toBeInTheDocument();
  expect(a).toHaveTextContent("Product A: 2 a day × 2.5 mg = 5 mg");
  expect(a).toHaveTextContent("Product B: 1 a day × 0.3 mg = 0.3 mg");
  expect(a).toHaveTextContent("Protocol: Protocol P");
  const b = card(total, "Substance B");
  expect(within(b).getByText("20 ug")).toBeInTheDocument();
  expect(within(b).getByText("1 mg")).toBeInTheDocument();
});

test("the page says when the total holds something that is not taken every day", async () => {
  const view = await open(EXAMPLE);
  expect(screen.getByText(t.someDays)).toBeInTheDocument();
  view.unmount();
  const everyDay = EXAMPLE.in_use.map((item) => ({ ...item, cadence: EXAMPLE.in_use[5].cadence }));
  await open({ ...EXAMPLE, in_use: everyDay });
  expect(screen.queryByText(t.someDays)).toBeNull();
});

// scenario: protocols::what-the-total-leaves-out-is-named
test("each thing that is not counted is named with its reason", async () => {
  await open(EXAMPLE);
  const left = screen.getByRole("list", { name: t.left });
  expect(within(left).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
    "Item A: the label of Product A gives no amount for Substance C.",
    `${EXAMPLE.in_use[2].name}: no product is linked to it.`,
    "Item D: taken only when needed.",
    "Item E: the number of units of Product A a day is not given.",
    "Item F: what Product C contains is not recorded.",
    "Item G: its first day has not come yet.",
  ]);
});

test("the reasons are those of the contract, and the example holds each one", () => {
  const codes = [...CONTRACT.components.schemas.TakingNotCounted.properties.reason.enum].sort();
  expect(EXAMPLE.not_counted.map((row) => row.reason).sort()).toEqual(codes);
  for (const locale of LOCALES) expect(Object.keys(takingStrings[locale].reasons).sort()).toEqual(codes);
});

test("a reason that the page does not know is shown with its code", async () => {
  await open({ ...EXAMPLE, not_counted: [{ ...EXAMPLE.not_counted[1], name: "Item X", reason: "new_code" }] });
  expect(screen.getByText(/^Item X: not counted.*new_code/)).toBeInTheDocument();
});

describe.each(LOCALES)("states in %s", (locale) => {
  const words = takingStrings[locale];

  test("everything", async () => {
    const { container } = await open(EXAMPLE, locale);
    expect(screen.getByRole("heading", { level: 1, name: words.title })).toBeInTheDocument();
    expect(document.title).toBe(`${words.title} — biohack.it`);
    expect(section(words.total)).toHaveTextContent(words.totalNote);
    expect(container).not.toHaveTextContent(/[{}]/);
    await expectAccessible(container);
  });

  test("nothing in use, with something paused: no total", async () => {
    const { container } = await open({ ...NOTHING, paused: EXAMPLE.paused }, locale);
    expect(screen.getByText(words.nothing)).toBeInTheDocument();
    expect(href(container, words.describe)).toBe("/protocols/new");
    expect(section(words.paused)).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: words.total })).toBeNull();
    await expectAccessible(container);
  });

  test("no product linked: nothing to add up, and why", async () => {
    const { container } = await open(
      { ...NOTHING, in_use: [EXAMPLE.in_use[2]], not_counted: [EXAMPLE.not_counted[1]] },
      locale,
    );
    const total = section(words.total);
    expect(total).toHaveTextContent(words.noTotal);
    expect(total).not.toHaveTextContent(words.totalNote);
    expect(within(total).getAllByRole("listitem")).toHaveLength(1);
    await expectAccessible(container);
  });

  test("loading, then failed, then there after a retry", async () => {
    speak(locale);
    server([0], [500], [200, EXAMPLE]);
    const { container } = render(<TakingList />);
    expect(screen.getByRole("status")).toBeInTheDocument();
    for (let n = 0; n < 2; n += 1) {
      expect(await screen.findByRole("alert")).toHaveTextContent(words.failed);
      await expectAccessible(container);
      fireEvent.click(screen.getByRole("button", { name: words.retry }));
      expect(screen.getByRole("heading", { level: 1 })).toHaveFocus();
      expect(screen.getByRole("status")).toHaveTextContent(words.loading);
    }
    expect(await screen.findByRole("heading", { level: 2, name: words.inUse })).toBeInTheDocument();
  });

  test.each([401, 403])("signed out (%i)", async (status) => {
    speak(locale);
    server([status, {}]);
    const { container } = render(<TakingList />);
    const alert = await screen.findByRole("alert");
    await waitFor(() => expect(alert).toHaveTextContent(words.signedOut));
    expect(href(alert, words.signIn)).toBe("/sign-in?next=%2Ftaking");
    expect(screen.queryByRole("button")).toBeNull();
    await expectAccessible(container);
  });

  test("the way in is on Today and on the protocols", async () => {
    speak(locale);
    server([200, { date: "2026-03-02", items: [], no_schedule: [] }]);
    const today = render(<TodayPage />);
    await waitFor(() => expect(href(today.container, words.title)).toBe("/taking"));
    today.unmount();
    server([200, []]);
    const list = render(<ProtocolList />);
    await waitFor(() => expect(href(list.container, words.title)).toBe("/taking"));
  });
});

test("an answer of another shape is a failure, never an empty list", async () => {
  server([200, { in_use: [] }]);
  render(<TakingList />);
  expect(await screen.findByRole("alert")).toHaveTextContent(t.failed);
});

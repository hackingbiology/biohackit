// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import TodayPage from "@/app/today/page";
import RootLayout from "@/app/layout";
import { BottomNav, NavLinks } from "@/components/BottomNav";
import { intakesStrings, todayStrings, type Locale } from "@/lib/i18n";


const ITEMS = [
  {
    kind: "intake",
    id: null,
    name: "Creatine",
    occurrence_index: 1,
    time: "08:00",
    state: null,
    mark_url: "/api/daily-log/intakes/1/1/0/2026-11-30/1/",
    mark_method: "PUT",
  },
  {
    kind: "therapy_session",
    id: 2,
    name: "Sauna",
    time: null,
    state: null,
    mark_url: "/api/protocols/therapy-sessions/2/state/",
    mark_method: "POST",
  },
  {
    kind: "exercise_session",
    key: "2026-11-30/run/0",
    name: "run",
    time: null,
    state: null,
    mark_url: "/api/protocols/exercise/sessions/2026-11-30/run/0/",
    mark_method: "PUT",
  },
];

type Reply = { status: number; body?: unknown };
let calls: { url: string; method: string; body: unknown }[];

function mockApi(today: Reply, mark: Reply = { status: 200, body: {} }) {
  calls = [];
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    calls.push({ url: String(url), method, body: init?.body });
    const r = method === "GET" ? today : mark;
    return {
      ok: r.status >= 200 && r.status < 300,
      status: r.status,
      json: async () => r.body ?? {},
    } as Response;
  }) as unknown as typeof fetch;
}

beforeEach(() => {
  document.cookie = "csrftoken=abc";});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("lists due items with time and state", async () => {
  mockApi({ status: 200, body: { date: "2026-11-30", items: ITEMS } });
  render(<TodayPage />);
  expect(await screen.findByText("Creatine")).toBeInTheDocument();
  expect(screen.getByText("08:00")).toBeInTheDocument();
  expect(screen.getAllByText("No set time")).toHaveLength(2);
  expect(screen.getAllByText("Not marked")).toHaveLength(3);
  expect(screen.getByRole("heading", { name: "Therapy sessions" })).toBeInTheDocument();
});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("one tap marks only that item, with one request to its mark_url", async () => {
  mockApi({ status: 200, body: { date: "2026-11-30", items: ITEMS } });
  render(<TodayPage />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Mark as done: Creatine" }),
  );
  await waitFor(() => expect(screen.getAllByText("Not marked")).toHaveLength(2));
  const marks = calls.filter((c) => c.method !== "GET");
  expect(marks).toHaveLength(1);
  expect(marks[0].url).toMatch(/\/api\/daily-log\/intakes\/1\/1\/0\/2026-11-30\/1\/$/);
  expect(marks[0].method).toBe("PUT");
  expect(marks[0].body).toBe(JSON.stringify({ state: "done" }));
  const row = screen.getByText("Creatine").closest("li") as HTMLElement;
  expect(within(row).getByRole("status")).toHaveTextContent("Done");
  expect(within(row).queryByRole("button")).toBeNull();
  expect(document.activeElement).not.toBe(document.body);
  expect(row.contains(document.activeElement)).toBe(true);
});

// scenario: daily-log-and-adherence::one-tap-logging
test("two intakes of the same thing have their own names, and one tap marks the chosen one", async () => {
  const second = { ...ITEMS[0], occurrence_index: 2, mark_url: "/api/daily-log/intakes/1/1/0/2026-11-30/2/" };
  const once = { ...ITEMS[0], name: "Item B", mark_url: "/api/daily-log/intakes/1/1/1/2026-11-30/1/" };
  mockApi({ status: 200, body: { items: [ITEMS[0], second, once] } });
  render(<TodayPage />);
  expect(await screen.findByText("Creatine, intake 1")).toBeInTheDocument();
  expect(screen.getByText("Creatine, intake 2")).toBeInTheDocument();
  expect(screen.getAllByRole("button").map((b) => b.getAttribute("aria-label"))).toEqual([
    "Mark all 3 as taken: 08:00",
    "Mark as done: Creatine, intake 1",
    "Mark as done: Creatine, intake 2",
    "Mark as done: Item B",
  ]);
  await userEvent.click(screen.getByRole("button", { name: "Mark as done: Creatine, intake 2" }));
  await waitFor(() => expect(screen.getAllByText("Not marked")).toHaveLength(2));
  const marks = calls.filter((c) => c.method !== "GET");
  expect(marks.map((c) => c.url.endsWith(second.mark_url))).toEqual([true]);
  expect(screen.getByRole("button", { name: "Mark as done: Creatine, intake 1" })).toBeInTheDocument();
});

// scenario: daily-log-and-adherence::one-tap-logging
test("two interventions with one name, each taken once, have their own names, kept after a mark", async () => {
  const evening = { ...ITEMS[0], time: "evening" };
  const morning = { ...ITEMS[0], time: "morning", mark_url: "/api/daily-log/intakes/1/1/1/2026-11-30/1/" };
  const session = { ...ITEMS[1], name: "Creatine" };
  expect([evening.occurrence_index, morning.occurrence_index]).toEqual([1, 1]);
  mockApi({ status: 200, body: { items: [evening, morning, session] } });
  render(<TodayPage />);
  const first = (await screen.findByText("Creatine, intake 1")).closest("li") as HTMLElement;
  expect(within(screen.getByRole("region", { name: "evening" })).getByText("Creatine, intake 1")).toBe(
    within(first).getByText("Creatine, intake 1"),
  );
  expect(screen.getAllByRole("button").map((b) => b.getAttribute("aria-label"))).toEqual([
    "Mark as done: Creatine, intake 1",
    "Mark as done: Creatine, intake 2",
    "Mark as done: Creatine",
  ]);
  await userEvent.click(screen.getByRole("button", { name: "Mark as done: Creatine, intake 1" }));
  await waitFor(() => expect(within(first).getByRole("status")).toHaveTextContent("Done"));
  const marks = calls.filter((c) => c.method !== "GET");
  expect(marks.map((c) => c.url.endsWith(evening.mark_url))).toEqual([true]);
  expect(within(first).getByText("Creatine, intake 1")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Mark as done: Creatine, intake 2" })).toBeInTheDocument();
});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("a double tap while the request is in flight sends one mark", async () => {
  mockApi({ status: 200, body: { items: ITEMS } });
  const base = global.fetch;
  global.fetch = jest.fn((url: string, init?: RequestInit) => {
    if (init?.method && init.method !== "GET") {
      calls.push({ url, method: init.method, body: init.body });
      return new Promise<Response>(() => {});
    }
    return base(url, init);
  }) as unknown as typeof fetch;
  render(<TodayPage />);
  const button = await screen.findByRole("button", { name: "Mark as done: Creatine" });
  await userEvent.click(button);
  await userEvent.click(button);
  expect(calls.filter((c) => c.method !== "GET")).toHaveLength(1);
  expect(button).toHaveAttribute("aria-disabled", "true");
});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("partial and skipped items offer no Done button", async () => {
  const marked = [
    { ...ITEMS[0], state: "partial" },
    { ...ITEMS[1], state: "skipped" },
  ];
  mockApi({ status: 200, body: { items: marked } });
  render(<TodayPage />);
  expect(await screen.findByText("Partly done")).toBeInTheDocument();
  expect(screen.getByText("Skipped")).toBeInTheDocument();
  expect(screen.queryByRole("button")).toBeNull();
  expect(calls.filter((c) => c.method !== "GET")).toHaveLength(0);
});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("an exercise session shows a translated kind name", async () => {
  const item = { ...ITEMS[2], name: "strength" };
  mockApi({ status: 200, body: { items: [item] } });
  render(<TodayPage />);
  expect(await screen.findByText("Strength")).toBeInTheDocument();
  expect(screen.queryByText("strength")).toBeNull();
  expect(
    screen.getByRole("button", { name: "Mark as done: Strength" }),
  ).toBeInTheDocument();
});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("each item is marked with the method and the address it gives", async () => {
  mockApi({ status: 200, body: { items: ITEMS } });
  render(<TodayPage />);
  for (const { name } of ITEMS) {
    await userEvent.click(await screen.findByRole("button", { name: `Mark as done: ${name}` }));
  }
  await waitFor(() => expect(screen.queryByText("Not marked")).toBeNull());
  const marks = calls.filter((c) => c.method !== "GET");
  expect(marks.map((c) => c.method)).toEqual(ITEMS.map((i) => i.mark_method));
  ITEMS.forEach((item, n) => expect(marks[n].url.endsWith(item.mark_url)).toBe(true));
});

// scenario: mobile-experience::due-items-are-listed-and-marked-in-one-tap
test("a failed mark shows an error and keeps the state", async () => {
  mockApi({ status: 200, body: { items: ITEMS } }, { status: 400 });
  render(<TodayPage />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Mark as done: Creatine" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent("could not save");
  expect(screen.getAllByText("Not marked")).toHaveLength(3);
});

/** The first read gives `before`; each later one gives `after`. Every mark is a 409. */
function mockConflict(before: Reply, after: Reply) {
  mockApi(before, { status: 409, body: { detail: "x", mark_url: ITEMS[0].mark_url } });
  const base = global.fetch;
  let reads = 0;
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    if ((init?.method ?? "GET") !== "GET" || reads++ === 0) return base(url, init);
    return { ok: after.status === 200, status: after.status, json: async () => after.body ?? {} } as Response;
  }) as unknown as typeof fetch;
}

const NEW_PLAN = { ...ITEMS[0], mark_url: "/api/daily-log/intakes/1/2/0/2026-11-30/1/" };

// scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
test("an intake marked before a plan change is not marked twice: the list is read again", async () => {
  mockConflict(
    { status: 200, body: { items: [NEW_PLAN] } },
    { status: 200, body: { items: [{ ...ITEMS[0], id: 1, state: "done" }] } },
  );
  render(<TodayPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Mark as done: Creatine" }));
  const message = await screen.findByText(
    "This intake was already marked on this day. We reloaded the list.",
  );
  expect(message).toHaveAttribute("role", "alert");
  await waitFor(() => expect(message).toHaveFocus());
  const row = screen.getByText("Creatine").closest("li") as HTMLElement;
  expect(within(row).getByRole("status")).toHaveTextContent("Done");
  expect(screen.queryByRole("button")).toBeNull();
  expect(calls.filter((c) => c.method !== "GET")).toHaveLength(1);
});

test("a 409 whose reload fails does not say that the list was reloaded", async () => {
  mockConflict({ status: 200, body: { items: [NEW_PLAN] } }, { status: 500 });
  render(<TodayPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Mark as done: Creatine" }));
  const message = await screen.findByText("We could not load today's list. Please try again.");
  await waitFor(() => expect(message).toHaveFocus());
  expect(screen.queryByText(/We reloaded the list/)).toBeNull();
  expect(screen.getByRole("button", { name: "Mark as done: Creatine" })).toBeInTheDocument();
});

const free = (key: string, name: string, protocol = 1) => ({
  protocol,
  protocol_title: `Protocol ${protocol}`,
  intervention_key: key,
  intervention: name,
  schedule: "some evenings",
});

// scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
test("one intervention without a schedule is counted and named, with a link and nothing to mark", async () => {
  mockApi({ status: 200, body: { items: [], no_schedule: [free("0", "Item F")] } });
  render(<TodayPage />);
  expect(await screen.findByText("1 of your interventions has no schedule to tick off.")).toBeInTheDocument();
  expect(screen.getByText("Item F")).toBeVisible();
  expect(screen.getByText("Nothing is due today.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Add a schedule" })).toHaveAttribute("href", "/protocols/1");
  expect(screen.queryByRole("button")).toBeNull();
});

// scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
test("several are counted together, with one link for each protocol that says where it goes", async () => {
  const rows = [free("0", "Item F"), free("1", "Item G"), free("0", "Item F", 2)];
  mockApi({ status: 200, body: { items: ITEMS, no_schedule: rows } });
  const { container } = render(<TodayPage />);
  expect(await screen.findByText("3 of your interventions have no schedule to tick off.")).toBeInTheDocument();
  const links = screen.getAllByRole("link", { name: /^Add a schedule/ });
  expect(links.map((a) => [a.textContent, a.getAttribute("href")])).toEqual([
    ["Add a schedule: Protocol 1", "/protocols/1"],
    ["Add a schedule: Protocol 2", "/protocols/2"],
  ]);
  expect(screen.getByText("Item F, Item G")).toBeInTheDocument();
  expect(screen.getAllByText("Not marked")).toHaveLength(ITEMS.length);
  const { violations } = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(violations.map((v) => v.id)).toEqual([]);
});

test("without such an intervention there is no notice", async () => {
  mockApi({ status: 200, body: { items: ITEMS, no_schedule: [] } });
  render(<TodayPage />);
  await screen.findByText("Creatine");
  expect(screen.queryByText(/no schedule to tick off/)).toBeNull();
  expect(screen.queryByRole("link", { name: /^Add a schedule/ })).toBeNull();
});

test("the words of the notice exist in three languages", () => {
  for (const key of ["noScheduleOne", "noScheduleMany", "addSchedule"] as const) {
    expect(new Set(Object.values(todayStrings).map((t) => t[key])).size).toBe(3);
  }
  for (const t of Object.values(todayStrings)) expect(t.noScheduleMany).toContain("{n}");
});

// --- one action for a time of day, and its undo ------------------------------------------

const MARKED_AT = "2026-11-30T08:05:00.123456+00:00";
const numbers = (key: number) => ({ protocol: 1, version: 1, key, occurrence: 1 });
const taken = (key: number, state: string | null = null, time: string | null = "morning") => ({
  ...ITEMS[0],
  name: `Item ${key}`,
  time,
  state,
  mark_url: `/api/daily-log/intakes/1/1/${key}/2026-11-30/1/`,
});
const FIVE = [0, 1, 2, 3, 4].map((key) => taken(key, key === 2 ? "skipped" : null));
const answer = (...keys: number[]): Reply => ({
  status: 200,
  body: { date: "2026-11-30", marked_at: keys.length ? MARKED_AT : null, items: keys.map(numbers) },
});

/** `lists`: the answers of the reads in turn, the last one for all later reads. */
function mockGroup(lists: Reply[], replies: { POST?: Reply; DELETE?: Reply }) {
  calls = [];
  let reads = 0;
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    calls.push({ url: String(url), method, body: init?.body });
    const r =
      method === "GET"
        ? lists[Math.min(reads++, lists.length - 1)]
        : (replies[method as "POST" | "DELETE"] ?? { status: 500 });
    return { ok: r.status === 200, status: r.status, json: async () => r.body } as Response;
  }) as unknown as typeof fetch;
}

const listOf = (items: unknown[]): Reply => ({ status: 200, body: { items, no_schedule: [] } });
const sent = (method: string) => calls.filter((c) => c.method === method);
const button = (name: string) => screen.findByRole("button", { name });
const stateOf = (name: string) =>
  within(screen.getByText(name).closest("li") as HTMLElement).getByRole("status").textContent;
const OTHERS = "Mark the other 4 as taken: morning";

// scenario: daily-log-and-adherence::the-morning-in-one-tap
test("one action marks the other four of the morning, with one request, and the skipped one stays", async () => {
  mockGroup([listOf(FIVE)], { POST: answer(0, 1, 3, 4) });
  const { container } = render(<TodayPage />);
  const group = await button(OTHERS);
  expect(group).toHaveTextContent(/^Mark the other 4 as taken$/);
  expect(group).toHaveClass("min-h-11");
  group.focus();
  await userEvent.keyboard("{Enter}");
  const message = await screen.findByText("4 marked.");
  expect(message).toHaveAttribute("role", "status");
  expect(message).toHaveFocus();
  expect(calls.filter((c) => c.method !== "GET")).toHaveLength(1);
  expect(sent("POST")[0].url).toMatch(/\/api\/daily-log\/intakes\/bulk\/$/);
  expect(JSON.parse(String(sent("POST")[0].body))).toEqual({
    date: "2026-11-30",
    items: [0, 1, 3, 4].map(numbers),
  });
  expect(FIVE.map((i) => stateOf(i.name))).toEqual(["Done", "Done", "Skipped", "Done", "Done"]);
  expect(screen.getAllByRole("button").map((b) => b.getAttribute("aria-label"))).toEqual(["Undo: morning"]);
  const { violations } = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(violations.map((v) => v.id)).toEqual([]);
});

// scenario: daily-log-and-adherence::one-undo-for-the-group
test("undo sends back the answer of the action and clears those marks only", async () => {
  mockGroup([listOf(FIVE)], { POST: answer(0, 1, 3, 4), DELETE: answer(0, 1, 3, 4) });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  const undo = await button("Undo: morning");
  expect(undo).toHaveClass("min-h-11");
  undo.focus();
  await userEvent.keyboard("{Enter}");
  const message = await screen.findByText("4 no longer marked.");
  expect(message).toHaveFocus();
  expect(JSON.parse(String(sent("DELETE")[0].body))).toEqual(answer(0, 1, 3, 4).body);
  expect(FIVE.map((i) => stateOf(i.name))).toEqual([
    "Not marked",
    "Not marked",
    "Skipped",
    "Not marked",
    "Not marked",
  ]);
  expect(screen.queryByRole("button", { name: /^Undo/ })).toBeNull();
  expect(await button(OTHERS)).toBeInTheDocument();
});

test("only a named time with two or more unmarked intakes has the action", async () => {
  const items = [
    taken(0),
    taken(1),
    taken(2, null, "noon"),
    taken(3, "done", "noon"),
    taken(4, null, null),
    taken(5, null, null),
  ];
  mockGroup([listOf(items)], { POST: answer(0, 1) });
  render(<TodayPage />);
  expect(await button("Mark all 2 as taken: morning")).toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: /as taken/ })).toHaveLength(1);
  expect(screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent)).toEqual([
    "morning",
    "noon",
    "No set time",
  ]);
});

test("each time of day keeps its own undo", async () => {
  const items = [taken(0), taken(1), taken(2, null, "noon"), taken(3, null, "noon")];
  mockGroup([listOf(items)], { POST: answer(0, 1), DELETE: answer(0, 1) });
  render(<TodayPage />);
  await userEvent.click(await button("Mark all 2 as taken: morning"));
  const morning = await button("Undo: morning");
  mockGroup([listOf(items)], { POST: answer(2, 3), DELETE: answer(0, 1) });
  await userEvent.click(await button("Mark all 2 as taken: noon"));
  expect(await button("Undo: noon")).toBeInTheDocument();
  await userEvent.click(morning);
  expect(await button("Mark all 2 as taken: morning")).toBeInTheDocument();
  expect(items.map((i) => stateOf(i.name))).toEqual(["Not marked", "Not marked", "Done", "Done"]);
  expect(screen.getByRole("button", { name: "Undo: noon" })).toBeInTheDocument();
});

test("the number shown is the one of the server, and a list that changed is read again", async () => {
  const after = FIVE.map((i, key) => ({ ...i, state: ["partial", "done", "skipped", "done", "done"][key] }));
  mockGroup([listOf(FIVE), listOf(after)], { POST: answer(1, 3, 4) });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  const message = await screen.findByText("The list had changed. We reloaded it.");
  await waitFor(() => expect(message).toHaveFocus());
  expect(screen.getByText("3 marked.")).toBeInTheDocument();
  expect(stateOf("Item 0")).toBe("Partly done");
  expect(screen.getByRole("button", { name: "Undo: morning" })).toBeInTheDocument();
});

test("when all were marked elsewhere nothing is counted and there is no undo", async () => {
  const after = FIVE.map((i) => ({ ...i, state: "done" }));
  mockGroup([listOf(FIVE), listOf(after)], { POST: answer() });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  expect(await screen.findByText("The list had changed. We reloaded it.")).toBeInTheDocument();
  expect(screen.queryByText(/ marked\.$/)).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
});

test("an intake that is gone (404) reloads the list, and says when that fails", async () => {
  mockGroup([listOf(FIVE), listOf([taken(7)])], { POST: { status: 404 } });
  const first = render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  const message = await screen.findByText("The list had changed. We reloaded it.");
  await waitFor(() => expect(message).toHaveFocus());
  expect(screen.getByText("Item 7")).toBeInTheDocument();
  expect(screen.queryByText("Item 0")).toBeNull();
  first.unmount();
  mockGroup([listOf(FIVE), { status: 500 }], { POST: { status: 404 } });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  expect(await screen.findByText("We could not load today's list. Please try again.")).toBeInTheDocument();
  expect(screen.queryByText(/We reloaded it/)).toBeNull();
});

test("an undo that finds a changed mark reads the list again", async () => {
  const after = FIVE.map((i, key) => ({ ...i, state: key === 0 ? "partial" : key === 2 ? "skipped" : null }));
  mockGroup([listOf(FIVE), listOf(after)], { POST: answer(0, 1, 3, 4), DELETE: answer(1, 3, 4) });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  await userEvent.click(await button("Undo: morning"));
  const message = await screen.findByText("The list had changed. We reloaded it.");
  await waitFor(() => expect(message).toHaveFocus());
  expect(screen.getByText("3 no longer marked.")).toBeInTheDocument();
  expect(stateOf("Item 0")).toBe("Partly done");
  expect(screen.queryByRole("button", { name: /^Undo/ })).toBeNull();
});

const FAILURES: [string, Reply, string][] = [
  ["a failure", { status: 500 }, "We could not save that. Please try again."],
  ["an answer that is not understood", { status: 200, body: {} }, "We could not save that. Please try again."],
  ["too many requests", { status: 429 }, "Too many requests in a short time. Please wait a minute and try again."],
];

test.each(FAILURES)("%s keeps the list, the button and the focus, for the action and its undo", async (_, reply, text) => {
  mockGroup([listOf(FIVE)], { POST: reply });
  const first = render(<TodayPage />);
  const group = await button(OTHERS);
  await userEvent.click(group);
  expect(await screen.findByRole("alert")).toHaveTextContent(text);
  expect(group).toHaveFocus();
  expect(group).toHaveAttribute("aria-disabled", "false");
  expect(stateOf("Item 0")).toBe("Not marked");
  first.unmount();
  mockGroup([listOf(FIVE)], { POST: answer(0, 1, 3, 4), DELETE: reply });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  const undo = await button("Undo: morning");
  await userEvent.click(undo);
  expect(await screen.findByRole("alert")).toHaveTextContent(text);
  expect(undo).toHaveFocus();
  expect(stateOf("Item 0")).toBe("Done");
});

test("a lost connection is a failed action", async () => {
  mockGroup([listOf(FIVE)], {});
  const base = global.fetch;
  global.fetch = jest.fn((url: string, init?: RequestInit) =>
    init?.method === "POST" ? Promise.reject(new TypeError("offline")) : base(url, init),
  ) as unknown as typeof fetch;
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  expect(await screen.findByRole("alert")).toHaveTextContent("We could not save that.");
});

test.each([401, 403])("signed out in the meantime (%s): the page says so and takes the focus", async (status) => {
  mockGroup([listOf(FIVE)], { POST: { status } });
  render(<TodayPage />);
  await userEvent.click(await button(OTHERS));
  const text = await screen.findByText(/Sign in to see what is due today/);
  expect(text).toHaveFocus();
  expect(screen.getByRole("link", { name: "Sign in" })).toBeInTheDocument();
  expect(screen.queryByText("Item 0")).toBeNull();
});

test("while the action is on its way nothing is sent twice, for the group or for one intake", async () => {
  mockGroup([listOf(FIVE)], {});
  const base = global.fetch;
  global.fetch = jest.fn((url: string, init?: RequestInit) => {
    if (init?.method === "GET") return base(url, init);
    calls.push({ url, method: String(init?.method), body: init?.body });
    return new Promise<Response>(() => {});
  }) as unknown as typeof fetch;
  render(<TodayPage />);
  const group = await button(OTHERS);
  await userEvent.dblClick(group);
  await userEvent.click(screen.getByRole("button", { name: "Mark as done: Item 0" }));
  expect(calls.filter((c) => c.method !== "GET")).toHaveLength(1);
  expect(group).toHaveAttribute("aria-disabled", "true");
});

test("Today leads to the planner, also on an empty day", async () => {
  mockGroup([listOf([])], {});
  render(<TodayPage />);
  const link = await screen.findByRole("link", { name: "Your planner" });
  expect(link).toHaveAttribute("href", "/planner");
  expect(link).toHaveClass("min-h-11");
});

const GROUP_WORDS = ["markAll", "markOthers", "groupMarked", "groupUndone", "undo", "listChanged", "plannerLink"] as const;

test("the words of the action exist in three languages and keep the number", () => {
  for (const key of GROUP_WORDS) {
    expect(new Set(Object.values(todayStrings).map((t) => t[key])).size).toBe(3);
  }
  for (const t of Object.values(todayStrings)) {
    for (const key of GROUP_WORDS.slice(0, 4)) expect(t[key]).toContain("{n}");
  }
});

test.each(["it", "zh"] as Locale[])("the action, its result and its undo are shown in %s", async (locale) => {
  const language = jest.spyOn(window.navigator, "languages", "get").mockReturnValue([locale]);
  const single = jest.spyOn(window.navigator, "language", "get").mockReturnValue(locale);
  const t = todayStrings[locale];
  mockGroup([listOf(FIVE)], { POST: answer(0, 1, 3, 4), DELETE: { status: 429 } });
  render(<TodayPage />);
  await userEvent.click(await button(`${t.markOthers.replace("{n}", "4")}: morning`));
  expect(await screen.findByText(t.groupMarked.replace("{n}", "4"))).toHaveFocus();
  await userEvent.click(await button(`${t.undo}: morning`));
  expect(await screen.findByRole("alert")).toHaveTextContent(intakesStrings[locale].tooMany);
  expect(screen.getByRole("link", { name: t.plannerLink })).toBeInTheDocument();
  language.mockRestore();
  single.mockRestore();
});

test("signed-out and empty days are explained", async () => {
  mockApi({ status: 401 });
  const first = render(<TodayPage />);
  expect(await screen.findByText(/Sign in to see/)).toBeInTheDocument();
  first.unmount();
  mockApi({ status: 200, body: { items: [] } });
  render(<TodayPage />);
  expect(await screen.findByText("Nothing is due today.")).toBeInTheDocument();
});

// scenario: mobile-experience::today-is-reachable-in-two-taps
test("the bottom navigation links to Today and marks it current", () => {
  render(<NavLinks pathname="/today" />);
  const link = within(screen.getByRole("navigation")).getByRole("link", { name: "Today" });
  expect(link).toHaveAttribute("href", "/today");
  expect(link).toHaveAttribute("aria-current", "page");
});

// scenario: mobile-experience::today-is-reachable-in-two-taps
test("the root layout renders the bottom navigation", () => {
  const tree = RootLayout({ children: <p>page</p> });
  const body = (tree.props as { children: { props: { children: unknown[] } } }).children;
  const kids = body.props.children as { type: unknown }[];
  expect(kids.some((k) => k.type === BottomNav)).toBe(true);
});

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
import { todayStrings } from "@/lib/i18n";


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
  expect(within(first).getByText("evening")).toBeInTheDocument();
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

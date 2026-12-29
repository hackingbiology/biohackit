// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import TodayPage from "@/app/today/page";
import RootLayout from "@/app/layout";
import { BottomNav, NavLinks } from "@/components/BottomNav";


const ITEMS = [
  {
    kind: "intake",
    id: 1,
    name: "Creatine",
    time: "08:00",
    state: null,
    mark_url: "/api/daily-log/intakes/1/state/",
  },
  {
    kind: "therapy_session",
    id: 2,
    name: "Sauna",
    time: null,
    state: null,
    mark_url: "/api/protocols/therapy-sessions/2/state/",
  },
  {
    kind: "exercise_session",
    key: "2026-11-30/run/0",
    name: "run",
    time: null,
    state: null,
    mark_url: "/api/protocols/exercise/sessions/2026-11-30/run/0/",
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
  expect(marks[0].url).toMatch(/\/api\/daily-log\/intakes\/1\/state\/$/);
  expect(marks[0].method).toBe("POST");
  expect(marks[0].body).toBe(JSON.stringify({ state: "done" }));
  const row = screen.getByText("Creatine").closest("li") as HTMLElement;
  expect(within(row).getByRole("status")).toHaveTextContent("Done");
  expect(within(row).queryByRole("button")).toBeNull();
  expect(document.activeElement).not.toBe(document.body);
  expect(row.contains(document.activeElement)).toBe(true);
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
test("an exercise session is marked with PUT", async () => {
  mockApi({ status: 200, body: { items: ITEMS } });
  render(<TodayPage />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Mark as done: run" }),
  );
  await waitFor(() => expect(calls.some((c) => c.method === "PUT")).toBe(true));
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

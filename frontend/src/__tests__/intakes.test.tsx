// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import IntakesPage from "@/app/intakes/page";
import { intakesStrings } from "@/lib/i18n";
import type { NoSchedule } from "@/lib/intakes";

function intake(id: number, name: string, slot: string, amount: string, unit: string, state: string | null = null) {
  return {
    id: state === null ? null : id,
    mark_url: `/api/daily-log/intakes/1/1/${id}/2026-01-02/1/`,
    protocol: 1,
    intervention_key: String(id),
    intervention: name,
    occurrence_index: 1,
    dose: { amount, unit, basis: "absolute", provenance: "", provenance_source: "" },
    slot,
    state,
    marked_before_change: false,
  };
}

/** Every intake of the day comes from a schedule, and nothing lacks one. */
const SCHEDULED = { no_schedule: [] as NoSchedule[], has_schedule: true };

const DAY = {
  ...SCHEDULED,
  date: "2026-01-02",
  groups: [
    { slot: "morning", intakes: [intake(1, "Item A", "morning", "5", "g"), intake(2, "Item B", "morning", "2", "mg", "done")] },
    { slot: "", intakes: [intake(3, "Item C", "", "", "")] },
  ],
  reminders: [],
};

type Reply = { status: number; body?: unknown };
let puts: { url: string; body: Record<string, unknown> }[];
let clears: string[];

function mockApi(read: Reply, write: Reply = { status: 200, body: { id: 1, state: "done", amount: null, unit: "" } }) {
  puts = [];
  clears = [];
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === "PUT") puts.push({ url: String(url), body: JSON.parse(String(init.body)) });
    if (init?.method === "DELETE") clears.push(String(url));
    const r = init?.method === "GET" ? read : write;
    return { status: r.status, json: async () => r.body ?? {} } as Response;
  }) as unknown as typeof fetch;
}

beforeEach(() => {
  document.cookie = "csrftoken=abc";
});

function row(name: string): HTMLElement {
  return screen.getByText(name).closest("li") as HTMLElement;
}

// scenario: daily-log-and-adherence::one-tap-logging
test("shows dose and slot from the plan and sends only the state for done", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  expect(screen.getByRole("heading", { level: 1, name: "Intakes" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { level: 2, name: "morning" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { level: 2, name: "No set time of day" })).toBeInTheDocument();
  const a = row("Item A");
  expect(within(a).getByText("Dose: 5 g")).toBeInTheDocument();
  expect(within(a).getByText("Slot: morning")).toBeInTheDocument();
  expect(within(a).getByRole("status")).toHaveTextContent("Not marked");
  expect(within(row("Item C")).getByText("Dose: No dose in the plan")).toBeInTheDocument();
  expect(within(row("Item B")).getByRole("status")).toHaveTextContent("Done");

  await userEvent.click(within(a).getByRole("radio", { name: "Done" }));
  expect(puts).toHaveLength(0);
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(puts).toHaveLength(1));
  expect(puts[0].url).toContain("/api/daily-log/intakes/1/1/1/2026-01-02/1/");
  expect(puts[0].body).toEqual({ state: "done" });
  expect(Object.keys(puts[0].body)).not.toContain("amount");
  await waitFor(() => expect(within(a).getByRole("status")).toHaveTextContent("Done — Saved"));
});

test("skipped and missed are distinct states with plain labels", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  await userEvent.click(within(row("Item A")).getByRole("radio", { name: "Skipped (on purpose)" }));
  await userEvent.click(within(row("Item A")).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(puts).toHaveLength(1));
  await userEvent.click(within(row("Item C")).getByRole("radio", { name: "Missed (forgot)" }));
  await userEvent.click(within(row("Item C")).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(puts).toHaveLength(2));
  expect(puts.map((p) => p.body.state)).toEqual(["skipped", "missed"]);
});

test("partial without an amount sends only the state", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  expect(within(a).queryByLabelText(/Amount taken/)).toBeNull();
  await userEvent.click(within(a).getByRole("radio", { name: "Partly done" }));
  expect(puts).toHaveLength(0);
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(puts).toHaveLength(1));
  expect(puts[0].body).toEqual({ state: "partial" });
});

test("partial with an amount and unit sends both", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("radio", { name: "Partly done" }));
  await userEvent.type(within(a).getByLabelText(/Amount taken/), "2.5");
  await userEvent.type(within(a).getByLabelText("Unit"), "g");
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(puts).toHaveLength(1));
  expect(puts[0].body).toEqual({ state: "partial", amount: "2.5", unit: "g" });
});

test("an amount without a unit or a bad amount is stopped before sending", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("radio", { name: "Partly done" }));
  await userEvent.type(within(a).getByLabelText(/Amount taken/), "2");
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  expect(await within(a).findByRole("alert")).toHaveTextContent("Give a unit with the amount");
  await userEvent.clear(within(a).getByLabelText(/Amount taken/));
  await userEvent.type(within(a).getByLabelText(/Amount taken/), "abc");
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  expect(await within(a).findByRole("alert")).toHaveTextContent("plain number");
  expect(puts).toHaveLength(0);
});

test.each([
  [400, { detail: "amount must be a plain decimal" }, "plain number"],
  [400, { detail: "a day can be logged up to 366 days back (from 2025-01-02)" }, "You can mark a day up to 366 days back."],
  [400, { detail: "a day that has not come yet cannot be logged" }, "This day has not come yet."],
  [404, {}, "no longer exists"],
  [429, {}, "Too many requests"],
  [500, {}, "could not save"],
])("a %i refusal is shown in plain words", async (status, body, text) => {
  mockApi({ status: 200, body: DAY }, { status, body });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("radio", { name: "Missed (forgot)" }));
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  expect(await within(a).findByRole("alert")).toHaveTextContent(text);
  expect(within(a).getByRole("status")).toHaveTextContent("Not marked");
});

// scenario: daily-log-and-adherence::clearing-a-mark-makes-the-intake-pending-again
test("a mark is cleared with one button and the focus stays in the row", async () => {
  mockApi({ status: 200, body: DAY }, { status: 204 });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  expect(screen.getAllByRole("button", { name: /^Clear/ })).toHaveLength(1);
  const b = row("Item B");
  await userEvent.click(within(b).getByRole("button", { name: "Clear: Item B" }));
  await waitFor(() => expect(within(b).getByRole("status")).toHaveTextContent("Not marked — Cleared"));
  expect(clears).toHaveLength(1);
  expect(clears[0].endsWith("/api/daily-log/intakes/1/1/2/2026-01-02/1/")).toBe(true);
  expect(puts).toHaveLength(0);
  expect(within(b).queryByRole("button", { name: /^Clear/ })).toBeNull();
  for (const radio of within(b).getAllByRole("radio")) expect(radio).not.toBeChecked();
  expect(within(b).getByRole("status")).toHaveFocus();
});

test("an intake that was just marked can be cleared, and a refused clear keeps the mark", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("radio", { name: "Done" }));
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  const clear = await within(a).findByRole("button", { name: "Clear: Item A" });
  await userEvent.click(clear); // the mock answers 200, which is not "cleared"
  expect(await within(a).findByRole("alert")).toHaveTextContent("could not save");
  expect(within(a).getByRole("status")).toHaveTextContent("Done");
  expect(clear).toBeInTheDocument();
});

// scenario: daily-log-and-adherence::clearing-a-mark-makes-the-intake-pending-again
test("two intakes of the same thing have their own names, also in two slots", async () => {
  const first = intake(1, "Item A", "morning", "5", "g", "done");
  const second = { ...first, id: 2, slot: "", occurrence_index: 2, mark_url: "/api/daily-log/intakes/1/1/1/2026-01-02/2/" };
  const groups = [
    { slot: "morning", intakes: [first, intake(3, "Item B", "morning", "2", "mg", "done")] },
    { slot: "", intakes: [second] },
  ];
  mockApi({ status: 200, body: { ...SCHEDULED, date: "2026-01-02", groups, reminders: [] } }, { status: 204 });
  render(<IntakesPage />);
  expect(await screen.findByText("Item A, intake 1")).toBeInTheDocument();
  expect(screen.getByText("Item A, intake 2")).toBeInTheDocument();
  for (const name of ["Item A, intake 1", "Item A, intake 2", "Item B"]) {
    expect(screen.getByRole("group", { name: `What happened: ${name}` })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: `Clear: ${name}` })).toBeInTheDocument();
  }
  await userEvent.click(screen.getByRole("button", { name: "Clear: Item A, intake 2" }));
  await waitFor(() => expect(clears).toHaveLength(1));
  expect(clears[0].endsWith(second.mark_url)).toBe(true);
});

// scenario: daily-log-and-adherence::one-tap-logging
test("two interventions with one name, each taken once, have their own names, kept after a mark", async () => {
  const evening = intake(4, "Item A", "evening", "5", "g", "done");
  const morning = intake(1, "Item A", "morning", "5", "g", "done");
  expect([evening.occurrence_index, morning.occurrence_index]).toEqual([1, 1]);
  const groups = [
    { slot: "evening", intakes: [evening] },
    { slot: "morning", intakes: [morning, intake(3, "Item B", "morning", "2", "mg", "done")] },
  ];
  mockApi({ status: 200, body: { ...SCHEDULED, date: "2026-01-02", groups, reminders: [] } }, { status: 204 });
  render(<IntakesPage />);
  const first = (await screen.findByText("Item A, intake 1")).closest("li") as HTMLElement;
  expect(within(first).getByText("Slot: evening")).toBeInTheDocument();
  expect(within(row("Item A, intake 2")).getByText("Slot: morning")).toBeInTheDocument();
  const names = ["Item A, intake 1", "Item A, intake 2", "Item B"];
  const clearNames = screen.getAllByRole("button", { name: /^Clear/ }).map((b) => b.getAttribute("aria-label"));
  expect(clearNames).toEqual(names.map((n) => `Clear: ${n}`));
  await userEvent.click(screen.getByRole("button", { name: "Clear: Item A, intake 1" }));
  await waitFor(() => expect(within(first).getByRole("status")).toHaveTextContent("Not marked — Cleared"));
  expect(clears.map((url) => url.endsWith(evening.mark_url))).toEqual([true]);
  for (const name of names) {
    expect(screen.getByRole("group", { name: `What happened: ${name}` })).toBeInTheDocument();
  }
});

// scenario: daily-log-and-adherence::an-intake-that-is-not-due-cannot-be-marked
test("the words for clearing and for a day out of bounds exist in three languages", () => {
  for (const key of ["clear", "cleared", "occurrence", "dayTooOld", "dayNotYet"] as const) {
    const words = Object.values(intakesStrings).map((t) => t[key]);
    expect(new Set(words).size).toBe(3);
  }
});

/** Answers each GET with the next body (the last one stays), each PUT and DELETE with `write`. */
function mockReads(reads: Reply[], write: Reply) {
  mockApi(reads[0], write);
  const base = global.fetch;
  let n = 0;
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    if (init?.method !== "GET") return base(url, init);
    const r = reads[Math.min(n++, reads.length - 1)];
    return { status: r.status, json: async () => r.body ?? {} } as Response;
  }) as unknown as typeof fetch;
}

const dayOf = (...intakes: ReturnType<typeof intake>[]): Reply => ({
  status: 200,
  body: { ...SCHEDULED, date: "2026-01-02", groups: intakes.length ? [{ slot: "", intakes }] : [], reminders: [] },
});
const ALREADY = "This intake was already marked on this day. We reloaded the list.";
const CONFLICT = { status: 409, body: { detail: "x", mark_url: "/api/daily-log/intakes/1/1/1/2026-01-02/1/" } };

// scenario: daily-log-and-adherence::a-pause-keeps-the-marks-of-the-day
test("marks without a place in the present plan have their own section, last", async () => {
  const before = { ...intake(1, "Item A", "", "5", "g", "done"), marked_before_change: true };
  mockReads([dayOf(before, intake(2, "Item A", "", "7", "g"))], { status: 204 });
  render(<IntakesPage />);
  const section = await screen.findByRole("region", { name: "Marked before the plan changed" });
  expect(screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent)).toEqual([
    "No set time of day",
    "Marked before the plan changed",
  ]);
  expect(within(section).getAllByRole("listitem")).toHaveLength(1);
  expect(within(section).getByText("Item A, intake 2")).toBeInTheDocument();
  expect(within(section).getByText("Dose: 5 g")).toBeInTheDocument();
  expect(screen.queryByText("No intakes are due on this day.")).toBeNull();
});

// scenario: daily-log-and-adherence::a-pause-keeps-the-marks-of-the-day
test("after a pause the marks are listed and nothing is due", async () => {
  const marks = [1, 2, 3].map((n) => ({
    ...intake(n, `Item ${n}`, "", "5", "g", "done"),
    marked_before_change: true,
  }));
  mockReads([dayOf(...marks)], { status: 204 });
  render(<IntakesPage />);
  expect(await screen.findByText("No intakes are due on this day.")).toBeInTheDocument();
  const section = screen.getByRole("region", { name: "Marked before the plan changed" });
  expect(within(section).getAllByRole("listitem")).toHaveLength(3);
  expect(screen.getAllByRole("heading", { level: 2 })).toHaveLength(1);
});

// scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
test("a 409 reloads the list, says so and takes the focus", async () => {
  const asked = intake(9, "Item A", "", "7", "g");
  mockReads([dayOf(asked), dayOf(intake(1, "Item A", "", "5", "g", "done"))], CONFLICT);
  render(<IntakesPage />);
  await screen.findByText("Dose: 7 g");
  await userEvent.click(screen.getByRole("radio", { name: "Done" }));
  await userEvent.click(screen.getByRole("button", { name: "Save" }));
  const message = await screen.findByText(ALREADY);
  expect(message).toHaveAttribute("role", "alert");
  await waitFor(() => expect(message).toHaveFocus());
  expect(screen.queryByText("Dose: 7 g")).toBeNull();
  expect(within(row("Item A")).getByText("Dose: 5 g")).toBeInTheDocument();
  expect(within(row("Item A")).getByRole("status")).toHaveTextContent("Done");
  expect(puts).toHaveLength(1);
  fireEvent.change(screen.getByLabelText("Day"), { target: { value: "2026-02-03" } });
  expect(screen.queryByText(ALREADY)).toBeNull();
  expect(await screen.findByText("Item A")).toBeInTheDocument();
});

test("a 409 whose reload fails does not say that the list was reloaded", async () => {
  mockReads([dayOf(intake(9, "Item A", "", "7", "g")), { status: 500 }], CONFLICT);
  render(<IntakesPage />);
  await screen.findByText("Item A");
  await userEvent.click(screen.getByRole("radio", { name: "Done" }));
  await userEvent.click(screen.getByRole("button", { name: "Save" }));
  const message = await screen.findByText("We could not load the intakes. Please try again.");
  await waitFor(() => expect(message).toHaveFocus());
  expect(screen.queryByText(ALREADY)).toBeNull();
  expect(within(row("Item A")).getByRole("status")).toHaveTextContent("Not marked");
});

test("after a reload the choice of a row follows its stored state", async () => {
  const other = intake(2, "Item B", "", "1", "g");
  mockReads(
    [dayOf(intake(9, "Item A", "", "7", "g"), other), dayOf({ ...other, id: 2, state: "missed" })],
    CONFLICT,
  );
  render(<IntakesPage />);
  await screen.findByText("Item A");
  await userEvent.click(within(row("Item A")).getByRole("radio", { name: "Done" }));
  await userEvent.click(within(row("Item A")).getByRole("button", { name: "Save" }));
  await screen.findByText(ALREADY);
  const missed = within(row("Item B")).getByRole("radio", { name: "Missed (forgot)" });
  await waitFor(() => expect(missed).toBeChecked());
});

// scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
test("clearing a mark of the earlier plan shows the intake of the present one", async () => {
  mockReads(
    [dayOf(intake(1, "Item A", "", "5", "g", "done")), dayOf(intake(9, "Item A", "", "7", "g"))],
    { status: 204 },
  );
  render(<IntakesPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Clear: Item A" }));
  expect(await screen.findByText("Dose: 7 g")).toBeInTheDocument();
  expect(screen.queryByText("Dose: 5 g")).toBeNull();
  const message = screen.getByText("Cleared");
  await waitFor(() => expect(message).toHaveFocus());
});

test("a clear whose reload fails says that the list could not be loaded", async () => {
  const carried = { ...intake(1, "Item A", "", "5", "g", "done"), marked_before_change: true };
  mockReads([dayOf(carried), { status: 500 }], { status: 204 });
  render(<IntakesPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Clear: Item A" }));
  const message = await screen.findByText("We could not load the intakes. Please try again.");
  expect(message).toHaveAttribute("role", "alert");
  await waitFor(() => expect(message).toHaveFocus());
  expect(clears).toHaveLength(1);
  expect(within(row("Item A")).getByRole("status")).toHaveTextContent("Not marked");
});

// scenario: daily-log-and-adherence::a-marked-intake-is-not-asked-twice-after-a-change
test("the words for a changed plan exist in three languages", () => {
  for (const key of ["beforeChange", "alreadyMarked"] as const) {
    expect(new Set(Object.values(intakesStrings).map((t) => t[key])).size).toBe(3);
  }
});

const free = (key: string, name: string, schedule: string, protocol = 1): NoSchedule => ({
  protocol,
  protocol_title: `Protocol ${protocol}`,
  intervention_key: key,
  intervention: name,
  schedule,
});
const dayWith = (no_schedule: NoSchedule[], has_schedule: boolean, groups: unknown[] = []): Reply => ({
  status: 200,
  body: { date: "2026-01-02", groups, reminders: [], no_schedule, has_schedule },
});
const EMPTY = "No intakes are due on this day.";
const ADD_ONE = "Your protocol has no schedule to tick off. Add one to see your intakes here.";

// scenario: daily-log-and-adherence::an-intervention-without-a-typed-schedule-is-listed-not-dropped
test("what has no schedule has its own section, with a link and nothing to mark", async () => {
  mockApi(dayWith([free("1", "Item F", "some evenings"), free("2", "Item G", "")], true, DAY.groups));
  const { container } = render(<IntakesPage />);
  const section = await screen.findByRole("region", { name: "No schedule to tick off" });
  expect(screen.getAllByRole("heading", { level: 2 }).at(-1)).toHaveTextContent("No schedule to tick off");
  expect(within(section).getByText("Item F — some evenings")).toBeInTheDocument();
  expect(within(section).getByText("Item G")).toBeInTheDocument();
  expect(within(section).queryByText("Protocol 1")).toBeNull();
  const links = within(section).getAllByRole("link");
  expect(links.map((a) => [a.textContent, a.getAttribute("aria-label"), a.getAttribute("href")])).toEqual([
    ["Add a schedule", "Add a schedule: Item F", "/protocols/1"],
    ["Add a schedule", "Add a schedule: Item G", "/protocols/1"],
  ]);
  expect(within(section).queryByRole("radio")).toBeNull();
  expect(within(section).queryByRole("button")).toBeNull();
  const { violations } = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(violations.map((v) => v.id)).toEqual([]);
});

test("with two protocols each link says where it goes", async () => {
  mockApi(dayWith([free("0", "Item F", ""), free("0", "Item F", "", 2)], false));
  render(<IntakesPage />);
  const section = await screen.findByRole("region", { name: "No schedule to tick off" });
  expect(within(section).getByText("Protocol 2")).toBeInTheDocument();
  const links = within(section).getAllByRole("link");
  expect(links.map((a) => [a.getAttribute("aria-label"), a.getAttribute("href")])).toEqual([
    ["Add a schedule: Item F, Protocol 1", "/protocols/1"],
    ["Add a schedule: Item F, Protocol 2", "/protocols/2"],
  ]);
});

test.each([
  ["no schedule at all", [free("0", "Item F", "")], false, ADD_ONE],
  ["a schedule that falls on another day", [free("0", "Item F", "")], true, EMPTY],
  ["nothing to add a schedule to", [], false, EMPTY],
])("an empty day with %s says so", async (_, rows, hasSchedule, text) => {
  mockApi(dayWith(rows, hasSchedule));
  render(<IntakesPage />);
  expect(await screen.findByText(text)).toBeInTheDocument();
  expect(screen.queryByText(text === EMPTY ? ADD_ONE : EMPTY)).toBeNull();
  expect(screen.queryAllByRole("region")).toHaveLength(rows.length);
});

test("the words for what has no schedule exist in three languages", () => {
  for (const key of ["noSchedule", "addSchedule", "emptyNoSchedule"] as const) {
    expect(new Set(Object.values(intakesStrings).map((t) => t[key])).size).toBe(3);
  }
});

test("empty day and failed read", async () => {
  mockApi({ status: 200, body: { ...SCHEDULED, date: "2026-01-02", groups: [], reminders: [] } });
  const first = render(<IntakesPage />);
  expect(await screen.findByText("No intakes are due on this day.")).toBeInTheDocument();
  first.unmount();
  mockApi({ status: 500 });
  render(<IntakesPage />);
  expect(await screen.findByRole("alert")).toHaveTextContent("could not load");
});

test("a new day is read with its own date", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const picker = screen.getByLabelText("Day");
  fireEvent.change(picker, { target: { value: "2026-02-03" } });
  await waitFor(() =>
    expect((global.fetch as jest.Mock).mock.calls.some((c) => String(c[0]).endsWith("?date=2026-02-03"))).toBe(true),
  );
});

test("arrow keys move the choice without saving anything", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("radio", { name: "Done" }));
  await userEvent.keyboard("{ArrowDown}{ArrowDown}{ArrowDown}");
  expect(within(a).getByRole("radio", { name: "Missed (forgot)" })).toBeChecked();
  expect(puts).toHaveLength(0);
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(puts).toHaveLength(1));
  expect(puts[0].body).toEqual({ state: "missed" });
});

test("saving without a choice asks to choose first", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  expect(await within(a).findByRole("alert")).toHaveTextContent("Choose what happened first");
  expect(puts).toHaveLength(0);
});

test("a per-body-weight dose is labelled as such", async () => {
  const day = {
    ...SCHEDULED,
    date: "2026-01-02",
    groups: [{ slot: "", intakes: [{ ...intake(9, "Item W", "", "5", "mg/kg"), dose: { amount: "5", unit: "mg/kg", basis: "per_body_weight", provenance: "", provenance_source: "" } }] }],
    reminders: [],
  };
  mockApi({ status: 200, body: day });
  render(<IntakesPage />);
  await screen.findByText("Item W");
  expect(within(row("Item W")).getByText("Dose: 5 mg/kg (per body weight)")).toBeInTheDocument();
});

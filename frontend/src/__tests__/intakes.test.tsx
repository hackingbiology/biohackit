// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import IntakesPage from "@/app/intakes/page";

function intake(id: number, name: string, slot: string, amount: string, unit: string, state: string | null = null) {
  return {
    id,
    protocol: 1,
    intervention_key: String(id),
    intervention: name,
    occurrence_index: 0,
    dose: { amount, unit, basis: "absolute", provenance: "", provenance_source: "" },
    slot,
    state,
  };
}

const DAY = {
  date: "2026-01-02",
  groups: [
    { slot: "morning", intakes: [intake(1, "Item A", "morning", "5", "g"), intake(2, "Item B", "morning", "2", "mg", "done")] },
    { slot: "", intakes: [intake(3, "Item C", "", "", "")] },
  ],
  reminders: [],
};

type Reply = { status: number; body?: unknown };
let posts: { url: string; body: Record<string, unknown> }[];

function mockApi(read: Reply, write: Reply = { status: 200, body: { id: 1, state: "done", amount: null, unit: "" } }) {
  posts = [];
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    const post = init?.method === "POST";
    if (post) posts.push({ url: String(url), body: JSON.parse(String(init?.body)) });
    const r = post ? write : read;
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
test("shows dose and slot from the plan and posts only the state for done", async () => {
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
  expect(posts).toHaveLength(0);
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(posts).toHaveLength(1));
  expect(posts[0].url).toContain("/api/daily-log/intakes/1/state/");
  expect(posts[0].body).toEqual({ state: "done" });
  expect(Object.keys(posts[0].body)).not.toContain("amount");
  await waitFor(() => expect(within(a).getByRole("status")).toHaveTextContent("Done — Saved"));
});

test("skipped and missed are distinct states with plain labels", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  await userEvent.click(within(row("Item A")).getByRole("radio", { name: "Skipped (on purpose)" }));
  await userEvent.click(within(row("Item A")).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(posts).toHaveLength(1));
  await userEvent.click(within(row("Item C")).getByRole("radio", { name: "Missed (forgot)" }));
  await userEvent.click(within(row("Item C")).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(posts).toHaveLength(2));
  expect(posts.map((p) => p.body.state)).toEqual(["skipped", "missed"]);
});

test("partial without an amount sends only the state", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  expect(within(a).queryByLabelText(/Amount taken/)).toBeNull();
  await userEvent.click(within(a).getByRole("radio", { name: "Partly done" }));
  expect(posts).toHaveLength(0);
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(posts).toHaveLength(1));
  expect(posts[0].body).toEqual({ state: "partial" });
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
  await waitFor(() => expect(posts).toHaveLength(1));
  expect(posts[0].body).toEqual({ state: "partial", amount: "2.5", unit: "g" });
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
  expect(posts).toHaveLength(0);
});

test.each([
  [400, { detail: "amount must be a plain decimal" }, "plain number"],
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

test("empty day and failed read", async () => {
  mockApi({ status: 200, body: { date: "2026-01-02", groups: [], reminders: [] } });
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
  expect(posts).toHaveLength(0);
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(posts).toHaveLength(1));
  expect(posts[0].body).toEqual({ state: "missed" });
});

test("saving without a choice asks to choose first", async () => {
  mockApi({ status: 200, body: DAY });
  render(<IntakesPage />);
  await screen.findByText("Item A");
  const a = row("Item A");
  await userEvent.click(within(a).getByRole("button", { name: "Save" }));
  expect(await within(a).findByRole("alert")).toHaveTextContent("Choose what happened first");
  expect(posts).toHaveLength(0);
});

test("a per-body-weight dose is labelled as such", async () => {
  const day = {
    date: "2026-01-02",
    groups: [{ slot: "", intakes: [{ ...intake(9, "Item W", "", "5", "mg/kg"), dose: { amount: "5", unit: "mg/kg", basis: "per_body_weight", provenance: "", provenance_source: "" } }] }],
    reminders: [],
  };
  mockApi({ status: 200, body: day });
  render(<IntakesPage />);
  await screen.findByText("Item W");
  expect(within(row("Item W")).getByText("Dose: 5 mg/kg (per body weight)")).toBeInTheDocument();
});

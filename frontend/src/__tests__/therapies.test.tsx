// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import TherapiesPage from "@/app/therapies/page";
import MorePage from "@/app/more/page";
import { NavLinks } from "@/components/BottomNav";
import { moreStrings, therapiesStrings } from "@/lib/i18n";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let sent: { method: string; path: string; search: string; body: unknown }[] = [];

const t = therapiesStrings.en;
const TYPES = "/api/protocols/therapy-types/";
const THERAPIES = "/api/protocols/therapies/";

const typeRow = { id: 7, name: "Cold plunge", parameters: [{ name: "Water temperature", unit: "Cel" }] };
const therapyRow = {
  id: 3,
  therapy_type: 7,
  therapy_type_name: "Cold plunge",
  cadence: { mode: "daily", times_per_day: 1, days_of_week: null, interval_days: null },
  start_date: "2026-03-01",
  values: [{ parameter: "Water temperature", value: "-3", unit: "Cel" }],
};
const sessionRow = (id: number, state: string | null) => ({
  id,
  therapy: 3,
  due_date: `2026-03-0${id}`,
  occurrence_index: 1,
  state,
  state_set_at: null,
});

beforeEach(() => {
  sent = [];
  replies = {
    [`GET ${TYPES}`]: { status: 200, body: [] },
    [`GET ${THERAPIES}`]: { status: 200, body: [] },
  };
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const parsed = new URL(String(url));
    const method = init?.method ?? "GET";
    sent.push({
      method,
      path: parsed.pathname,
      search: parsed.search,
      body: typeof init?.body === "string" ? JSON.parse(init.body) : null,
    });
    const r = replies[`${method} ${parsed.pathname}`] ?? { status: method === "GET" ? 404 : 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const posts = (path: string) => sent.filter((s) => s.path === path && s.method === "POST");

// scenario: therapeutics-management::add-a-new-therapy
test("a user adds a therapy type with its own parameters, each with a unit, and nothing else", async () => {
  const user = userEvent.setup();
  replies[`POST ${TYPES}`] = { status: 201, body: typeRow };
  render(<TherapiesPage />);
  await screen.findByLabelText(t.typeName);
  await user.type(screen.getByLabelText(t.typeName), "Cold plunge");
  await user.click(screen.getByRole("button", { name: t.addParameter }));
  await user.type(screen.getByLabelText(`${t.parameterName} 1`), "Water temperature");
  await user.type(screen.getByLabelText(`${t.parameterUnit} 1`), "Cel");
  await user.click(screen.getByRole("button", { name: t.addType }));
  await screen.findByText(t.typeAdded);
  expect(posts(TYPES)[0].body).toEqual({
    name: "Cold plunge",
    parameters: [{ name: "Water temperature", unit: "Cel" }],
  });
});

const otherType = {
  id: 8,
  name: "Red light",
  parameters: [
    { name: "Wavelength", unit: "nm" },
    { name: "Distance", unit: "cm" },
  ],
};

// scenario: therapeutics-management::add-a-new-therapy
// scenario: therapeutics-management::parameters-differ-by-therapy
test("a new type is set up with a cadence, and each type exposes only its own parameters", async () => {
  const user = userEvent.setup();
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow, otherType] };
  replies[`POST ${THERAPIES}`] = { status: 201, body: { ...therapyRow, id: 4, therapy_type: 8, therapy_type_name: "Red light" } };
  render(<TherapiesPage />);
  await screen.findByLabelText(t.therapyType);
  await user.selectOptions(screen.getByLabelText(t.therapyType), "7");
  expect(screen.getByLabelText(`${t.value}: Water temperature`)).toBeInTheDocument();
  expect(screen.queryByLabelText(`${t.value}: Wavelength`)).toBeNull();
  await user.selectOptions(screen.getByLabelText(t.therapyType), "8");
  expect(screen.queryByLabelText(`${t.value}: Water temperature`)).toBeNull();
  expect(screen.getByLabelText(`${t.value}: Wavelength`)).toBeInTheDocument();
  expect(screen.getByLabelText(`${t.value}: Distance`)).toBeInTheDocument();
  await user.selectOptions(screen.getByLabelText(t.cadenceMode), "interval");
  await user.type(screen.getByLabelText(t.intervalDays), "2");
  await user.type(screen.getByLabelText(t.startDate), "2026-04-01");
  await user.type(screen.getByLabelText(`${t.value}: Wavelength`), "660");
  await user.type(screen.getByLabelText(`${t.unit}: Wavelength`), "nm");
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  await screen.findByText(t.therapyAdded);
  expect(posts(THERAPIES)[0].body).toEqual({
    therapy_type: 8,
    cadence: { mode: "interval", times_per_day: 1, days_of_week: null, interval_days: 2 },
    start_date: "2026-04-01",
    values: [{ parameter: "Wavelength", value: "660", unit: "nm" }],
  });
});

// scenario: therapeutics-management::no-default-dose-or-range
test("no parameter has a default, a placeholder number or a range field", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await screen.findByLabelText(t.typeName);
  await user.click(screen.getByRole("button", { name: t.addParameter }));
  await user.selectOptions(screen.getByLabelText(t.therapyType), "7");
  const fields = [
    ...screen.getAllByRole("textbox"),
    ...screen.getAllByRole("combobox"),
  ] as HTMLInputElement[];
  for (const f of fields.filter((x) => x.id.startsWith("therapy-value") || x.id.startsWith("therapy-unit"))) {
    expect(f).toHaveValue("");
    expect(f).not.toHaveAttribute("placeholder");
  }
  expect(screen.queryByLabelText(/default|minimum|maximum|range/i)).toBeNull();
});

// scenario: therapeutics-management::value-stored-with-its-unit
test("a value without a unit is blocked in the form, and the API refusal is shown in plain words", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`POST ${THERAPIES}`] = {
    status: 400,
    body: { detail: "the value of Water temperature needs a unit" },
  };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await screen.findByLabelText(t.therapyType);
  await user.selectOptions(screen.getByLabelText(t.therapyType), "7");
  await user.selectOptions(screen.getByLabelText(t.cadenceMode), "daily");
  await user.type(screen.getByLabelText(t.startDate), "2026-03-01");
  await user.type(screen.getByLabelText(`${t.value}: Water temperature`), "-3");
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent(`${t.needUnitFor} Water temperature.`);
  const unit = screen.getByLabelText(`${t.unit}: Water temperature`);
  expect(unit).toHaveAttribute("aria-invalid", "true");
  expect(unit.getAttribute("aria-describedby")).toContain(alert.id);
  expect(unit).toHaveFocus();
  expect(posts(THERAPIES)).toHaveLength(0);

  // The form's own check passes with a unit; a refusal from the API is then shown in plain words.
  await user.type(screen.getByLabelText(`${t.unit}: Water temperature`), "Cel");
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  await waitFor(() => expect(posts(THERAPIES)).toHaveLength(1));
  expect(posts(THERAPIES)[0].body).toEqual({
    therapy_type: 7,
    cadence: { mode: "daily", times_per_day: 1, days_of_week: null, interval_days: null },
    start_date: "2026-03-01",
    values: [{ parameter: "Water temperature", value: "-3", unit: "Cel" }],
  });
  expect(await screen.findByRole("alert")).toHaveTextContent("Give a unit for the value of Water temperature.");
});

test("the API 400 for a unit that differs from the defined one is shown as plain words", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`POST ${THERAPIES}`] = {
    status: 400,
    body: { detail: "the unit of Water temperature must be Cel" },
  };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await screen.findByLabelText(t.therapyType);
  await user.selectOptions(screen.getByLabelText(t.therapyType), "7");
  await user.selectOptions(screen.getByLabelText(t.cadenceMode), "daily");
  await user.type(screen.getByLabelText(t.startDate), "2026-03-01");
  await user.type(screen.getByLabelText(`${t.value}: Water temperature`), "2");
  await user.type(screen.getByLabelText(`${t.unit}: Water temperature`), "degF");
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  expect(await screen.findByRole("alert")).toHaveTextContent("The unit of Water temperature must be Cel.");
  expect(posts(THERAPIES)).toHaveLength(1);
});

test("a weekday schedule with no weekday is blocked, and a cadence refusal from the API is shown in plain words", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`POST ${THERAPIES}`] = { status: 400, body: { cadence: ["times_per_day must be an integer from 1 to 24"] } };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await screen.findByLabelText(t.therapyType);
  await user.selectOptions(screen.getByLabelText(t.therapyType), "7");
  await user.selectOptions(screen.getByLabelText(t.cadenceMode), "days_of_week");
  await user.type(screen.getByLabelText(t.startDate), "2026-03-01");
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needDays);
  expect(posts(THERAPIES)).toHaveLength(0);
  await user.click(screen.getByLabelText(t.weekdayNames[0]));
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  await waitFor(() => expect(posts(THERAPIES)).toHaveLength(1));
  expect(await screen.findByRole("alert")).toHaveTextContent("Sessions per day must be a whole number from 1 to 24.");
});

test("the Next sessions button stays mounted and focused while the next page loads", async () => {
  const many = (n: number) =>
    Array.from({ length: n }, (_, i) => sessionRow(i + 1, null));
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`GET ${THERAPIES}`] = { status: 200, body: [therapyRow] };
  replies[`GET ${THERAPIES}3/sessions/`] = {
    status: 200,
    body: { count: 9, next: "http://x/?page=2", previous: null, results: many(2) },
  };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await user.click(await screen.findByRole("button", { name: new RegExp(t.showSessions) }));
  const next = await screen.findByRole("button", { name: new RegExp(t.nextPage) });
  next.focus();
  await user.click(next);
  expect(screen.getByRole("button", { name: new RegExp(t.nextPage) })).toBe(next);
  await waitFor(() => expect(sent.filter((s) => s.path.endsWith("/sessions/"))).toHaveLength(2));
  expect(next).toBeInTheDocument();
  expect(next).toHaveFocus();
});

test("sessions can be retried after the first page failed to load", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`GET ${THERAPIES}`] = { status: 200, body: [therapyRow] };
  replies[`GET ${THERAPIES}3/sessions/`] = { status: 500, body: {} };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  const toggle = await screen.findByRole("button", { name: new RegExp(t.showSessions) });
  await user.click(toggle);
  expect(await screen.findByText(t.sessionsError)).toBeInTheDocument();
  replies[`GET ${THERAPIES}3/sessions/`] = {
    status: 200,
    body: { count: 1, next: null, previous: null, results: [sessionRow(1, null)] },
  };
  await user.click(screen.getByRole("button", { name: new RegExp(t.hideSessions) }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.showSessions) }));
  expect(await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" })).toBeInTheDocument();
  expect(screen.queryByText(t.sessionsError)).toBeNull();
});

test("the API refusal for a type name already in use is shown", async () => {
  replies[`POST ${TYPES}`] = {
    status: 400,
    body: { detail: "you already have a therapy type with this name" },
  };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await user.type(await screen.findByLabelText(t.typeName), "Cold plunge");
  await user.click(screen.getByRole("button", { name: t.addType }));
  expect(await screen.findByRole("alert")).toHaveTextContent("you already have a therapy type with this name");
});

test("therapies are listed with their values and units, and sessions show 'no state' when unmarked", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`GET ${THERAPIES}`] = { status: 200, body: [therapyRow] };
  replies[`GET ${THERAPIES}3/sessions/`] = {
    status: 200,
    body: { count: 2, next: null, previous: null, results: [sessionRow(1, null), sessionRow(2, "done")] },
  };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  expect(await screen.findByText("Water temperature: -3 Cel")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: new RegExp(t.showSessions) }));
  const first = await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  expect(within(first).getByText(t.noState)).toBeInTheDocument();
  expect(within(screen.getByRole("group", { name: "Cold plunge 2026-03-02 #1" })).getByText(t.states.done, { selector: "p" })).toBeInTheDocument();
  expect(sent.filter((s) => s.path.endsWith("/sessions/"))[0].search).toBe("?page=1");
  expect(sent.every((s) => /^\/api\/protocols\/therap(y-types|ies)\//.test(s.path))).toBe(true);
  expect(posts(THERAPIES + "3/sessions/")).toHaveLength(0);
});

test("a failed load never says there are no therapies yet", async () => {
  replies[`GET ${THERAPIES}`] = { status: 500, body: {} };
  render(<TherapiesPage />);
  expect(await screen.findByText(t.loadError)).toBeInTheDocument();
  expect(screen.queryByText(t.noTherapies)).toBeNull();
});

test("a pending load shows loading, not an empty list", () => {
  render(<TherapiesPage />);
  expect(screen.getByText(t.loading)).toBeInTheDocument();
  expect(screen.queryByText(t.noTherapies)).toBeNull();
});

// scenario: mobile-experience::today-is-reachable-in-two-taps
test("the bottom nav is one row of four links and every section is reachable from it or from /more", () => {
  const { container } = render(<NavLinks pathname="/nutrition" />);
  const nav = within(screen.getByRole("navigation"));
  const links = nav.getAllByRole("link");
  expect(links).toHaveLength(4);
  expect(container.querySelector("ul")?.className).toMatch(/nowrap/);
  const reachable = new Set(links.map((l) => l.getAttribute("href")));
  render(<MorePage />);
  for (const s of moreStrings.en.sections) {
    expect(within(screen.getByRole("main")).getByRole("link", { name: s.label })).toHaveAttribute("href", s.href);
    reachable.add(s.href);
  }
  for (const href of ["/today", "/substances", "/therapies", "/exercise", "/nutrition", "/settings"]) {
    expect(reachable.has(href)).toBe(true);
  }
  expect(nav.getByRole("link", { name: "Nutrition" })).toHaveAttribute("aria-current", "page");
});

async function openSessions(rows: unknown[]) {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`GET ${THERAPIES}`] = { status: 200, body: [therapyRow] };
  replies[`GET ${THERAPIES}3/sessions/`] = {
    status: 200,
    body: { count: rows.length, next: null, previous: null, results: rows },
  };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await user.click(await screen.findByRole("button", { name: new RegExp(t.showSessions) }));
  return user;
}

const SESSIONS = `${THERAPIES}3/sessions/`;

// scenario: therapeutics-management::session-scheduled-and-reminded
test("a user creates the pending sessions of a chosen window and they are listed with 'No state'", async () => {
  const user = await openSessions([]);
  expect(await screen.findByText(t.noSessions)).toBeInTheDocument();
  const from = screen.getByLabelText(t.fromDate);
  expect(from).toHaveValue("");
  expect(screen.getByLabelText(t.toDate)).toHaveValue("");
  await user.click(screen.getByRole("button", { name: new RegExp(t.createSessions) }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needWindow);
  expect(posts(SESSIONS)).toHaveLength(0);

  replies[`POST ${SESSIONS}`] = { status: 200, body: [sessionRow(1, null), sessionRow(2, null)] };
  replies[`GET ${SESSIONS}`] = {
    status: 200,
    body: { count: 2, next: null, previous: null, results: [sessionRow(1, null), sessionRow(2, null)] },
  };
  await user.type(from, "2026-03-01");
  await user.type(screen.getByLabelText(t.toDate), "2026-03-02");
  await user.click(screen.getByRole("button", { name: new RegExp(t.createSessions) }));
  const first = await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  expect(within(first).getByText(t.noState)).toBeInTheDocument();
  expect(within(screen.getByRole("group", { name: "Cold plunge 2026-03-02 #1" })).getByText(t.noState)).toBeInTheDocument();
  expect(posts(SESSIONS)[0].body).toEqual({ from: "2026-03-01", to: "2026-03-02" });
});

// scenario: therapeutics-management::session-scheduled-and-reminded
test.each([
  [400, { detail: "sessions can be created up to 366 days ahead (until 2027-12-01)" }, "Sessions can be created up to 366 days ahead, until 2027-12-01. Choose an earlier last day."],
  [400, { detail: "sessions can be created up to 366 days back (from 2025-12-01)" }, "Sessions can be created up to 366 days back, from 2025-12-01. Choose a later first day."],
  [400, { detail: "a therapy can store at most 10000 sessions" }, "A therapy can store at most 10000 sessions. This window would go over that, so choose a shorter one."],
  [404, { detail: "Not found." }, therapiesStrings.en.sessionGone],
  [429, { detail: "Request was throttled." }, therapiesStrings.en.tooMany],
])("a %i refusal when creating sessions is shown in plain words", async (status, body, words) => {
  const user = await openSessions([]);
  replies[`POST ${SESSIONS}`] = { status, body };
  await user.type(screen.getByLabelText(t.fromDate), "2026-03-01");
  await user.type(screen.getByLabelText(t.toDate), "2026-03-02");
  await user.click(screen.getByRole("button", { name: new RegExp(t.createSessions) }));
  expect(await screen.findByRole("alert")).toHaveTextContent(words);
});

// scenario: therapeutics-management::session-logged
test("a user marks a session done and the state and its time are shown; there is no clear", async () => {
  const user = await openSessions([sessionRow(1, null)]);
  const group = await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  expect(within(group).getAllByRole("button").map((r) => r.textContent)).toEqual([
    "Done",
    "Partial",
    "Skipped",
    "Missed",
  ]);
  replies[`POST ${THERAPIES.replace("therapies", "therapy-sessions")}1/state/`] = {
    status: 200,
    body: { ...sessionRow(1, "done"), state_set_at: "2026-03-01T08:00:00Z" },
  };
  await user.click(within(group).getByRole("button", { name: "Done" }));
  expect(await within(group).findByText(/2026-03-01T08:00:00Z/)).toHaveTextContent(`${t.states.done} (${t.stateSetAt}`);
  expect(within(group).getByRole("button", { name: "Done" })).toHaveAttribute("aria-pressed", "true");
  expect(within(group).getByRole("button", { name: "Missed" })).toHaveAttribute("aria-pressed", "false");
  const marks = sent.filter((s) => s.path === "/api/protocols/therapy-sessions/1/state/");
  expect(marks).toHaveLength(1);
  expect(marks[0].body).toEqual({ state: "done" });
});

test("a refused or throttled mark is shown in plain words and the state stays as it was", async () => {
  const user = await openSessions([sessionRow(1, null)]);
  const group = await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  replies["POST /api/protocols/therapy-sessions/1/state/"] = { status: 429, body: {} };
  await user.click(within(group).getByRole("button", { name: "Missed" }));
  expect(await within(group).findByRole("alert")).toHaveTextContent(t.tooMany);
  expect(within(group).getByText(t.noState)).toBeInTheDocument();
});

test("a page read that started before a save cannot overwrite the saved state", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow] };
  replies[`GET ${THERAPIES}`] = { status: 200, body: [therapyRow] };
  replies[`GET ${SESSIONS}`] = {
    status: 200,
    body: { count: 2, next: "http://x/?page=2", previous: null, results: [sessionRow(1, null)] },
  };
  replies["POST /api/protocols/therapy-sessions/1/state/"] = { status: 200, body: sessionRow(1, "skipped") };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await user.click(await screen.findByRole("button", { name: new RegExp(t.showSessions) }));
  const next = await screen.findByRole("button", { name: new RegExp(t.nextPage) });
  let release: () => void = () => undefined;
  const gate = new Promise<void>((r) => (release = r));
  const real = global.fetch;
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    if (String(url).includes("page=2")) await gate;
    return real(url as string, init);
  }) as unknown as typeof fetch;
  replies[`GET ${SESSIONS}`] = {
    status: 200,
    body: { count: 2, next: null, previous: null, results: [sessionRow(2, null)] },
  };
  await user.click(next);
  const group = screen.getByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  await user.click(within(group).getByRole("button", { name: "Skipped" }));
  await within(group).findByText(t.states.skipped, { selector: "p" });
  release();
  await screen.findByRole("group", { name: "Cold plunge 2026-03-02 #1" });
  const first = screen.getByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  expect(within(first).getByText(t.states.skipped, { selector: "p" })).toBeInTheDocument();
});

// scenario: therapeutics-management::session-scheduled-and-reminded
test("a reversed window is blocked, and an empty reply says nothing was stored", async () => {
  const user = await openSessions([]);
  await user.type(screen.getByLabelText(t.fromDate), "2026-03-05");
  await user.type(screen.getByLabelText(t.toDate), "2026-03-02");
  await user.click(screen.getByRole("button", { name: new RegExp(t.createSessions) }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.windowReversed);
  expect(posts(SESSIONS)).toHaveLength(0);

  replies[`POST ${SESSIONS}`] = { status: 200, body: [] };
  await user.clear(screen.getByLabelText(t.fromDate));
  await user.type(screen.getByLabelText(t.fromDate), "2026-03-01");
  await user.click(screen.getByRole("button", { name: new RegExp(t.createSessions) }));
  await waitFor(() => expect(posts(SESSIONS)).toHaveLength(1));
  expect(await screen.findByText(t.noneInWindow)).toBeInTheDocument();
  expect(screen.queryByText(t.sessionsCreated)).not.toBeInTheDocument();
});

// scenario: therapeutics-management::value-stored-with-its-unit
test("switching the therapy type clears the missing-unit error", async () => {
  replies[`GET ${TYPES}`] = { status: 200, body: [typeRow, { ...typeRow, id: 8, name: "Sauna" }] };
  const user = userEvent.setup();
  render(<TherapiesPage />);
  await screen.findByLabelText(t.therapyType);
  await user.selectOptions(screen.getByLabelText(t.therapyType), "7");
  await user.selectOptions(screen.getByLabelText(t.cadenceMode), "daily");
  await user.type(screen.getByLabelText(t.startDate), "2026-03-01");
  await user.type(screen.getByLabelText(`${t.value}: Water temperature`), "-3");
  await user.click(screen.getByRole("button", { name: t.addTherapy }));
  expect(await screen.findByRole("alert")).toHaveTextContent(`${t.needUnitFor} Water temperature.`);
  expect(screen.getByLabelText(`${t.unit}: Water temperature`)).toHaveAttribute("aria-invalid", "true");
  expect(posts(THERAPIES)).toHaveLength(0);
  await user.selectOptions(screen.getByLabelText(t.therapyType), "8");
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(screen.getByLabelText(`${t.unit}: Water temperature`)).not.toHaveAttribute("aria-invalid");
});

test("the focused state button keeps focus while the mark is saved, with no disabled attribute", async () => {
  const user = await openSessions([sessionRow(1, null)]);
  const group = await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  let release: () => void = () => undefined;
  const gate = new Promise<void>((r) => (release = r));
  const real = global.fetch;
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    if (String(url).includes("therapy-sessions")) await gate;
    return real(url as string, init);
  }) as unknown as typeof fetch;
  replies["POST /api/protocols/therapy-sessions/1/state/"] = { status: 200, body: sessionRow(1, "done") };
  const done = within(group).getByRole("button", { name: "Done" });
  await user.click(done);
  await waitFor(() => expect(done).toHaveAttribute("aria-disabled", "true"));
  expect(done).not.toBeDisabled();
  expect(done).toHaveFocus();
  await user.click(within(group).getByRole("button", { name: "Missed" }));
  release();
  await waitFor(() => expect(done).toHaveAttribute("aria-disabled", "false"));
  expect(sent.filter((s) => s.path === "/api/protocols/therapy-sessions/1/state/")).toHaveLength(1);
});

test("the announcement after a save uses the translated state label, not the raw code", async () => {
  const user = await openSessions([sessionRow(1, null)]);
  const group = await screen.findByRole("group", { name: "Cold plunge 2026-03-01 #1" });
  replies["POST /api/protocols/therapy-sessions/1/state/"] = {
    status: 200,
    body: { ...sessionRow(1, "partial"), state_set_at: "2026-03-01T08:00:00Z" },
  };
  await user.click(within(group).getByRole("button", { name: "Partial" }));
  const status = await screen.findByText(new RegExp(`^${t.stateSaved}`));
  expect(status).toHaveTextContent(`${t.stateSaved} Cold plunge 2026-03-01 #1, ${t.states.partial} ${t.stateSetAt}`);
});

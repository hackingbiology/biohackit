// SPDX-License-Identifier: AGPL-3.0-or-later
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
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needUnit);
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
  expect(await screen.findByText(/Due 2026-03-01/)).toBeInTheDocument();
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
  const first = await screen.findByText(/Due 2026-03-01/);
  expect(first).toHaveTextContent(`${t.dueOn} 2026-03-01 #1: ${t.noState}`);
  expect(screen.getByText(/Due 2026-03-02/)).toHaveTextContent(t.states.done);
  expect(sent.filter((s) => s.path.endsWith("/sessions/"))[0].search).toBe("?page=1");
  expect(sent.every((s) => /^\/api\/protocols\/therap(y-types|ies)\//.test(s.path))).toBe(true);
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

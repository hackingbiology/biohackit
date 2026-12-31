// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ProtocolDetail } from "@/components/ProtocolDetail";
import { ProtocolNew } from "@/components/ProtocolNew";
import { protocolStrings } from "@/lib/i18n";
import type { Intervention, Protocol } from "@/lib/protocols";

interface Sent {
  method: string;
  path: string;
  body: Record<string, unknown> | null;
}

const SUBSTANCES = "GET /api/substances/";
const PATCH = "PATCH /api/protocols/5/";
const t = protocolStrings.en;

let sent: Sent[] = [];
let replies: Record<string, { status: number; body: unknown }> = {};

// Placeholder values: none of these names, units, ids or codes is real.
const substance = (id: number, name: string) => ({
  id,
  name,
  substance_class: "",
  class_source: "",
  class_fetched_on: null,
  codes: [],
  catalog_entries: [],
});

beforeEach(() => {
  sent = [];
  replies = { [SUBSTANCES]: { status: 200, body: [substance(3, "Substance A"), substance(4, "Substance B")] } };
  window.history.replaceState(null, "", "/protocols/new");
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const r = replies[`${method} ${path}`] ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const BASE: Intervention = {
  name: "Substance A",
  amount: "0.50",
  unit: "xa",
  schedule: "free text, as I like",
  basis: "absolute",
  provenance: "",
  provenance_source: "",
  route: "",
  formulation: "",
};
/** The keys of BASE that a save sends. */
const SENT_BASE = { name: "Substance A", amount: "0.50", unit: "xa", schedule: "free text, as I like", basis: "absolute" };

const protocol = (extra: Partial<Protocol> = {}): Protocol => ({
  id: 5,
  title: "Protocol 5",
  state: "draft",
  origin: "community",
  level: "medical",
  in_effect_since: null,
  tracked_since: "2026-01-02",
  history: "analytic",
  lineage_note: "",
  interventions: [BASE],
  cycles: [],
  measures: [],
  goals: [],
  latest_version: null,
  published: false,
  ...extra,
});
const active = (extra: Partial<Protocol> = {}) => protocol({ state: "active", latest_version: 1, ...extra });

async function open(p: Protocol): Promise<void> {
  window.history.pushState({}, "", "/protocols/5");
  replies["GET /api/protocols/5/"] = { status: 200, body: p };
  replies["GET /api/protocols/5/versions/"] = { status: 200, body: [] };
  replies[PATCH] = { status: 200, body: p };
  render(<ProtocolDetail />);
  await screen.findByLabelText(t.fieldTitle);
}

const writes = () => sent.filter((s) => s.method !== "GET").map((s) => s.body);
const field = (id: string) => document.getElementById(id) as HTMLInputElement;
const save = (name: string) => userEvent.click(screen.getByRole("button", { name }));
const setDate = (id: string, value: string) => fireEvent.change(field(id), { target: { value } });

function expectRefused(id: string, text: string): void {
  const message = screen.getByText(text);
  expect(message).toHaveAttribute("role", "alert");
  expect(field(id)).toHaveFocus();
  expect(field(id)).toHaveAttribute("aria-invalid", "true");
  expect(field(id).getAttribute("aria-describedby")?.split(" ")).toContain(message.id);
  // Beside the field: in the same block, not above the save button.
  expect(message.parentElement).toContainElement(field(id));
  expect(writes()).toEqual([]);
}

// scenario: daily-log-and-adherence::schedule-saved-with-the-protocol
test("'Every 2 days' with a first day is saved as a typed value and the free text stays", async () => {
  const user = userEvent.setup();
  await open(protocol());
  await user.selectOptions(screen.getByLabelText(t.fieldWhen), t.whenInterval);
  expect(screen.getByLabelText(t.fieldEvery)).toHaveValue("");
  await user.type(screen.getByLabelText(t.fieldEvery), "2");
  setDate("pb-iv-0-first-day", "2026-03-04");
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([
    {
      interventions: [
        {
          ...SENT_BASE,
          cadence: { mode: "interval", times_per_day: 1, days_of_week: null, interval_days: 2 },
          cadence_start: "2026-03-04",
        },
      ],
    },
  ]);
  expect(screen.getByLabelText(t.colSchedule)).toHaveValue(BASE.schedule);
});

const daily = { mode: "daily", times_per_day: 1, days_of_week: null, interval_days: null } as const;
const weekly = { mode: "days_of_week", times_per_day: 2, days_of_week: [1, 4], interval_days: null } as const;
const interval = { mode: "interval", times_per_day: 1, days_of_week: null, interval_days: 3 } as const;
const KINDS: [string, Partial<Intervention>][] = [
  ["whenNone", {}],
  ["whenDaily", { cadence: { ...daily } }],
  ["whenWeekdays", { cadence: { ...weekly, days_of_week: [1, 4] } }],
  ["whenInterval", { cadence: { ...interval }, cadence_start: "2026-03-04" }],
  ["whenNeeded", { as_needed: true }],
];

// scenario: daily-log-and-adherence::schedule-saved-with-the-protocol
test.each(KINDS)("a new draft with the choice %s sends exactly its keys", async (choice, keys) => {
  const user = userEvent.setup();
  const opened = jest.fn();
  replies["POST /api/protocols/"] = { status: 201, body: protocol() };
  render(<ProtocolNew open={opened} />);
  await user.type(screen.getByLabelText(t.fieldTitle), "My draft");
  await user.click(screen.getByRole("button", { name: t.addIntervention }));
  await user.type(screen.getByLabelText(t.colName), "Substance A");
  expect(screen.getByLabelText(t.fieldWhen)).toHaveValue("");
  await user.selectOptions(screen.getByLabelText(t.fieldWhen), t[choice as "whenNone"]);
  if (choice === "whenWeekdays") {
    await user.click(screen.getByRole("checkbox", { name: "Thursday" }));
    await user.click(screen.getByRole("checkbox", { name: "Monday" }));
    await user.clear(screen.getByLabelText(t.fieldTimes));
    await user.type(screen.getByLabelText(t.fieldTimes), "2");
  }
  if (choice === "whenInterval") {
    await user.type(screen.getByLabelText(t.fieldEvery), "3");
    setDate("pb-iv-0-first-day", "2026-03-04");
  }
  await save(t.createButton);
  await waitFor(() => expect(opened).toHaveBeenCalled());
  expect(writes()).toEqual([
    {
      title: "My draft",
      interventions: [{ name: "Substance A", amount: "", unit: "", schedule: "", basis: "absolute", ...keys }],
    },
  ]);
}, 30000);

// scenario: daily-log-and-adherence::schedule-saved-with-the-protocol
test.each(KINDS)("a draft with the choice %s can be activated and shows it afterwards", async (choice, keys) => {
  const user = userEvent.setup();
  const interventions = [{ ...BASE, ...keys }];
  await open(protocol({ interventions }));
  replies[PATCH] = { status: 200, body: active({ interventions }) };
  await user.type(field("state-reason"), "Starting");
  await save(t.stateChangeButton);
  await screen.findByRole("heading", { name: t.versionedHeading });
  expect(writes()).toEqual([{ state: "active", reason: "Starting" }]);
  expect(screen.getByRole("option", { name: t[choice as "whenNone"], selected: true })).toBeInTheDocument();
});

test("a draft may lack the first day of an interval; starting it asks for the day and sends nothing", async () => {
  const user = userEvent.setup();
  await open(protocol({ interventions: [BASE, { ...BASE, cadence: { ...interval } }] }));
  await user.type(screen.getByLabelText(t.fieldTitle), "!");
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([{ title: "Protocol 5!" }]);

  await user.type(field("state-reason"), "Starting");
  await save(t.stateChangeButton);
  expect(field("state-error")).toHaveTextContent(t.needFirstDayFirst.replace("{n}", "2"));
  await waitFor(() => expect(field("state-error")).toHaveFocus());
  expect(writes()).toHaveLength(1);
});

test("another choice removes the values that no longer apply", async () => {
  const user = userEvent.setup();
  await open(protocol({ interventions: [{ ...BASE, cadence: { ...interval, times_per_day: 2 }, cadence_start: "2026-03-04" }] }));
  const when = screen.getByLabelText(t.fieldWhen);
  await user.selectOptions(when, t.whenDaily);
  expect(screen.getByLabelText(t.fieldTimes)).toHaveValue("2");
  await user.selectOptions(when, t.whenInterval);
  expect(screen.getByLabelText(t.fieldEvery)).toHaveValue("");
  expect(screen.getByLabelText(t.fieldFirstDay)).toHaveValue("");
  await user.selectOptions(when, t.whenNeeded);
  expect(screen.queryByLabelText(t.fieldTimes)).toBeNull();
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([{ interventions: [{ ...SENT_BASE, as_needed: true }] }]);
});

const FULL: Partial<Protocol> = {
  interventions: [
    { ...BASE, cadence: { ...interval, times_per_day: 2 }, cadence_start: "2026-03-04", substance_id: 4, phase: "titration" },
    // A first day the API accepts with any schedule, although the form asks for it with an interval only.
    { ...BASE, name: "Substance B", cadence: { ...daily }, cadence_start: "2026-03-05", phase: "initiation" },
    { ...BASE, name: "Substance C", as_needed: true, substance_id: 99, phase: "maintenance" },
  ],
  measures: [{ loinc_code: "0000-A", purpose: "safety", interval_days: 30, optional: true }],
};

test("a change of names only keeps every planning key; an untouched protocol gives no change", async () => {
  const user = userEvent.setup();
  await open(protocol(FULL));
  await save(t.saveButton);
  expect(await screen.findByText(t.nothingChanged)).toBeInTheDocument();
  expect(writes()).toEqual([]);

  await user.type(screen.getAllByLabelText(t.colName)[0], "!");
  await user.type(screen.getByLabelText(t.fieldLoinc), "B");
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([
    {
      interventions: [
        {
          ...SENT_BASE,
          name: "Substance A!",
          cadence: { mode: "interval", times_per_day: 2, days_of_week: null, interval_days: 3 },
          cadence_start: "2026-03-04",
          substance_id: 4,
          phase: "titration",
        },
        { ...SENT_BASE, name: "Substance B", cadence: { ...daily }, cadence_start: "2026-03-05", phase: "initiation" },
        { ...SENT_BASE, name: "Substance C", as_needed: true, substance_id: 99, phase: "maintenance" },
      ],
      measures: [{ loinc_code: "0000-AB", purpose: "safety", interval_days: 30, optional: true }],
    },
  ]);
});

test("a version without the first day is refused beside the field, and the words go with the next edit", async () => {
  const user = userEvent.setup();
  await open(active());
  await user.selectOptions(screen.getByLabelText(t.fieldWhen), t.whenInterval);
  await user.type(screen.getByLabelText(t.fieldEvery), "2");
  await user.type(field("ver-reason"), "Why");
  await save(t.saveVersionButton);
  expect(t.needFirstDay).toBe("Choose the first day.");
  expectRefused("pb-iv-0-first-day", t.needFirstDay);
  setDate("pb-iv-0-first-day", "2026-03-04");
  expect(screen.queryByText(t.needFirstDay)).toBeNull();
});

test("no weekday is refused beside the days", async () => {
  const user = userEvent.setup();
  await open(protocol());
  await user.selectOptions(screen.getByLabelText(t.fieldWhen), t.whenWeekdays);
  await save(t.saveButton);
  expect(t.needWeekday).toBe("Choose at least one day of the week.");
  const message = screen.getByText(t.needWeekday);
  expect(field("pb-iv-0-day-1")).toHaveFocus();
  expect(field("pb-iv-0-day-1")).toHaveAttribute("aria-describedby", message.id);
  expect(screen.getByRole("group", { name: t.fieldWeekdays })).toContainElement(message);
  expect(writes()).toEqual([]);
});

test.each(["", "0", "367", "2.5", "-1", "x"])("the interval '%s' is refused beside the field", async (typed) => {
  const user = userEvent.setup();
  await open(protocol());
  await user.selectOptions(screen.getByLabelText(t.fieldWhen), t.whenInterval);
  if (typed !== "") await user.type(screen.getByLabelText(t.fieldEvery), typed);
  await save(t.saveButton);
  expect(t.needInterval).toBe("Give a whole number of days, 1 to 366.");
  expectRefused("pb-iv-0-every", t.needInterval);
});

test("the repeat of a test is empty at first, refused out of range, and sent with the optional mark", async () => {
  const user = userEvent.setup();
  await open(protocol({ measures: [{ loinc_code: "0000-A", purpose: "safety" }] }));
  const repeat = screen.getByLabelText(t.fieldRepeat);
  expect(repeat).toHaveValue("");
  expect(repeat).not.toHaveAttribute("placeholder");
  await user.type(repeat, "367");
  await save(t.saveButton);
  expectRefused("pb-ms-0-repeat", t.needInterval);
  await user.clear(repeat);
  await user.type(repeat, "366");
  await user.click(screen.getByRole("checkbox", { name: t.fieldOptionalTest }));
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([{ measures: [{ loinc_code: "0000-A", purpose: "safety", interval_days: 366, optional: true }] }]);
});

test("a refusal of the API for the times a day shows as today", async () => {
  const user = userEvent.setup();
  await open(protocol({ interventions: [{ ...BASE, cadence: { ...daily } }] }));
  replies[PATCH] = { status: 400, body: { "interventions[0].cadence": "times_per_day must be an integer." } };
  await user.clear(screen.getByLabelText(t.fieldTimes));
  await save(t.saveButton);
  expect(await screen.findByText("interventions[0].cadence: times_per_day must be an integer.")).toHaveAttribute("id", "pb-alert");
});

test("no substance is chosen from the name; the chosen one and the phase are sent", async () => {
  const user = userEvent.setup();
  await open(protocol());
  const list = screen.getByLabelText(t.fieldSubstance);
  // The name of the intervention is exactly the name of a catalog substance.
  await screen.findByRole("option", { name: "Substance A" });
  expect(list).toHaveValue("");
  expect(Array.from((list as HTMLSelectElement).options).map((o) => o.text)).toEqual([t.substanceNone, "Substance A", "Substance B"]);
  expect(screen.getByLabelText(t.fieldPhase)).toHaveValue("");
  expect(screen.getByText(t.planningPublic)).toBeInTheDocument();
  await user.selectOptions(list, "Substance B");
  await user.selectOptions(screen.getByLabelText(t.fieldPhase), t.phaseMaintenance);
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([{ interventions: [{ ...SENT_BASE, substance_id: 4, phase: "maintenance" }] }]);
});

test("an empty catalog says so", async () => {
  replies[SUBSTANCES] = { status: 200, body: [] };
  await open(protocol());
  expect(await screen.findByText("The catalog is empty, so nothing can be linked yet.")).toBeInTheDocument();
  expect(screen.getByLabelText(t.fieldSubstance)).toHaveValue("");
});

test("when the catalog cannot be read the saved link is kept, and it can be read again", async () => {
  const user = userEvent.setup();
  replies[SUBSTANCES] = { status: 500, body: {} };
  await open(protocol({ interventions: [{ ...BASE, substance_id: 4 }] }));
  const note = await screen.findByText(t.substancesFailed);
  const list = screen.getByLabelText(t.fieldSubstance);
  expect(list.getAttribute("aria-describedby")?.split(" ")).toContain(note.id);
  expect(list).toHaveValue("4");
  await user.type(screen.getByLabelText(t.colName), "!");
  await save(t.saveButton);
  await screen.findByText(t.saved);
  expect(writes()).toEqual([{ interventions: [{ ...SENT_BASE, name: "Substance A!", substance_id: 4 }] }]);

  replies[SUBSTANCES] = { status: 200, body: [substance(4, "Substance B")] };
  await user.click(screen.getByRole("button", { name: t.substancesRetry }));
  expect(await screen.findByRole("option", { name: "Substance B", selected: true })).toBeInTheDocument();
  expect(screen.queryByText(t.substancesFailed)).toBeNull();
  expect(list).toHaveFocus();
});

test("an edit of an active protocol sends the new keys with the reason and clears a stale acknowledgment", async () => {
  const user = userEvent.setup();
  await open(active());
  replies[PATCH] = { status: 400, body: { acknowledge: ["Edit statement."] } };
  await user.selectOptions(screen.getByLabelText(t.fieldWhen), t.whenDaily);
  await user.type(field("ver-reason"), "Why");
  await save(t.saveVersionButton);
  await user.click(await screen.findByRole("checkbox", { name: t.ackLabel }));

  await user.selectOptions(screen.getByLabelText(t.fieldPhase), t.phaseInitiation);
  expect(screen.queryByRole("checkbox", { name: t.ackLabel })).toBeNull();
  replies[PATCH] = { status: 200, body: active() };
  await save(t.saveVersionButton);
  await screen.findByText(t.savedVersion);
  expect(writes()[1]).toEqual({
    interventions: [{ ...SENT_BASE, cadence: { ...daily }, phase: "initiation" }],
    reason: "Why",
  });
});

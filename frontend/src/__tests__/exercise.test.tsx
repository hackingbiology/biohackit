// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ExercisePage from "@/app/exercise/page";
import { exerciseStrings } from "@/lib/i18n";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let sent: { method: string; path: string; search: string; body: unknown }[] = [];

const t = exerciseStrings.en;
const PROFILE = "/api/protocols/exercise/profile/";
const LIST = "/api/protocols/exercise/sessions/";
const SESSION = "/api/protocols/exercise/sessions/2026-03-05/strength/1/";

const session = (state: string | null, note = "", index = 1) => ({
  date: "2026-03-05",
  kind: "strength",
  occurrence_index: index,
  state,
  note,
  state_set_at: state ? "2026-03-05T08:00:00+00:00" : null,
});

const listOf = (...sessions: unknown[]) => ({ status: 200, body: { from: "x", to: "x", sessions } });

beforeEach(() => {
  sent = [];
  replies = {
    [`GET ${PROFILE}`]: { status: 404, body: {} },
    [`GET ${LIST}`]: listOf(),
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

const writes = (path: string) => sent.filter((s) => s.path === path && s.method !== "GET");

async function openPage() {
  render(<ExercisePage />);
  await screen.findByText(t.noProfile);
}

async function pickDay() {
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
}

// scenario: exercise-reporting::activity-declared-not-micro-managed
test("the activity profile is the four yes/no answers, with an optional schedule and start date, and nothing else", async () => {
  const user = userEvent.setup();
  const saved = {
    strength: true,
    cardio: false,
    mobility: false,
    hiit: true,
    strength_cadence: { mode: "days_of_week", times_per_day: 1, days_of_week: [1, 4], interval_days: null },
    cardio_cadence: null,
    mobility_cadence: null,
    start_date: "2026-03-02",
    updated_at: "2026-03-02T00:00:00+00:00",
  };
  replies[`PUT ${PROFILE}`] = { status: 200, body: saved };
  await openPage();
  await user.click(screen.getByLabelText(t.kinds.strength));
  await user.selectOptions(screen.getByLabelText(`${t.schedule} (${t.kinds.strength})`), "days_of_week");
  await user.click(screen.getByLabelText(t.weekdayNames[0]));
  await user.click(screen.getByLabelText(t.weekdayNames[3]));
  await user.click(screen.getByLabelText(t.hiit));
  fireEvent.change(screen.getByLabelText(t.startDate), { target: { value: "2026-03-02" } });
  await user.click(screen.getByRole("button", { name: t.saveProfile }));
  expect(await screen.findByText(t.profileSaved)).toBeInTheDocument();
  expect(writes(PROFILE).map((w) => w.body)).toEqual([
    {
      strength: true,
      cardio: false,
      mobility: false,
      hiit: true,
      strength_cadence: { mode: "days_of_week", times_per_day: 1, days_of_week: [1, 4], interval_days: null },
      cardio_cadence: null,
      mobility_cadence: null,
      start_date: "2026-03-02",
    },
  ]);
});

// scenario: exercise-reporting::activity-declared-not-micro-managed
test("a profile without any schedule is sent with null cadences and no start date", async () => {
  const user = userEvent.setup();
  replies[`PUT ${PROFILE}`] = {
    status: 200,
    body: {
      strength: false,
      cardio: true,
      mobility: false,
      hiit: false,
      strength_cadence: null,
      cardio_cadence: null,
      mobility_cadence: null,
      start_date: null,
      updated_at: "x",
    },
  };
  await openPage();
  await user.click(screen.getByLabelText(t.kinds.cardio));
  await user.click(screen.getByRole("button", { name: t.saveProfile }));
  expect(await screen.findByText(t.profileSaved)).toBeInTheDocument();
  expect(writes(PROFILE)[0].body).toMatchObject({
    strength: false,
    cardio: true,
    cardio_cadence: null,
    start_date: null,
  });
});

// scenario: exercise-reporting::activity-level-without-met-values
test("the page asks for no sets, repetitions, load, duration, intensity or MET, and shows no number of its own", async () => {
  const { container } = render(<ExercisePage />);
  await screen.findByText(t.noProfile);
  await userEvent.setup().click(screen.getByLabelText(t.kinds.strength));
  await userEvent.setup().selectOptions(screen.getByLabelText(`${t.schedule} (${t.kinds.strength})`), "interval");
  const labels = Array.from(container.querySelectorAll("label, legend")).map((n) => n.textContent ?? "");
  // "HIIT (high-intensity interval training)" is the name of an answer, not an intensity field.
  const text = [container.textContent ?? "", ...labels].join(" ").replace(/high-intensity interval training/g, "");
  expect(text).not.toMatch(/\bsets?\b|\breps?\b|repetition|\bload\b|duration|minutes|intensity|\bMET\b|kcal|calorie|level\b/i);
  // The only numeric inputs are the schedule ones (sessions per day, days between sessions).
  const named = Array.from(container.querySelectorAll("input:not([type=checkbox])")).map((i) => i.id);
  expect(named.sort()).toEqual(
    ["exercise-day", "exercise-start", "exercise-strength-interval", "exercise-strength-times"].sort(),
  );
});

test("the API's refusal of a schedule without a start date is shown in plain words", async () => {
  const user = userEvent.setup();
  replies[`PUT ${PROFILE}`] = {
    status: 400,
    body: { detail: "start_date must be a date such as 2026-01-31 when a cadence is given" },
  };
  await openPage();
  await user.click(screen.getByLabelText(t.kinds.mobility));
  await user.selectOptions(screen.getByLabelText(`${t.schedule} (${t.kinds.mobility})`), "daily");
  await user.click(screen.getByRole("button", { name: t.saveProfile }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Give a start date when you set a schedule.");
  expect(screen.queryByText(t.profileSaved)).toBeNull();
});

test("a stored profile is loaded into the form", async () => {
  replies[`GET ${PROFILE}`] = {
    status: 200,
    body: {
      strength: true,
      cardio: false,
      mobility: true,
      hiit: false,
      strength_cadence: { mode: "interval", times_per_day: 1, days_of_week: null, interval_days: 3 },
      cardio_cadence: null,
      mobility_cadence: null,
      start_date: "2026-03-01",
      updated_at: "x",
    },
  };
  render(<ExercisePage />);
  expect(await screen.findByLabelText(t.kinds.strength)).toBeChecked();
  expect(screen.getByLabelText(t.kinds.cardio)).not.toBeChecked();
  expect(screen.getByLabelText(t.kinds.mobility)).toBeChecked();
  expect(screen.getByLabelText(`${t.intervalDays} (${t.kinds.strength})`)).toHaveValue("3");
  expect(screen.getByLabelText(t.startDate)).toHaveValue("2026-03-01");
  expect(screen.queryByText(t.noProfile)).toBeNull();
});

test("a failed read of the profile says so and shows no form", async () => {
  replies[`GET ${PROFILE}`] = { status: 500, body: {} };
  render(<ExercisePage />);
  await waitFor(() => expect(screen.getAllByText(t.loadError).length).toBeGreaterThan(0));
  expect(screen.queryByRole("button", { name: t.saveProfile })).toBeNull();
});

// scenario: exercise-reporting::weekly-strength-session-logged
test("a due session is marked with one of four states and a note, then cleared, with no set-level field", async () => {
  const user = userEvent.setup();
  replies[`GET ${LIST}`] = listOf(session(null));
  replies[`PUT ${SESSION}`] = { status: 200, body: session("partial", "Short on time") };
  replies[`DELETE ${SESSION}`] = { status: 204, body: null };
  await openPage();
  await pickDay();
  await waitFor(() => expect(screen.getByTestId("exercise-strength-1-state")).toHaveTextContent(t.noState));
  expect(sent.some((s) => s.path === LIST && s.search === "?date=2026-03-05")).toBe(true);
  expect(screen.getByRole("button", { name: `${t.clear} (${t.kinds.strength})` })).toBeDisabled();

  await user.type(screen.getByLabelText(`${t.note} (${t.kinds.strength})`), "Short on time");
  await user.click(screen.getByRole("button", { name: `${t.states.partial} (${t.kinds.strength})` }));
  await waitFor(() =>
    expect(screen.getByTestId("exercise-strength-1-state")).toHaveTextContent(t.states.partial),
  );
  expect(writes(SESSION).map((w) => w.body)).toEqual([{ state: "partial", note: "Short on time" }]);
  expect(screen.getByText(t.sessionSaved)).toBeInTheDocument();
  // The pressed button stays focusable during the save (aria-disabled, not disabled): focus is not lost (WCAG 2.4.3).
  expect(screen.getByRole("button", { name: `${t.states.partial} (${t.kinds.strength})` })).toHaveFocus();
  expect(screen.getByRole("button", { name: `${t.states.partial} (${t.kinds.strength})` })).toHaveAttribute(
    "aria-disabled",
    "false",
  );
  expect(screen.getByRole("button", { name: `${t.states.partial} (${t.kinds.strength})` })).toHaveAttribute(
    "aria-pressed",
    "true",
  );

  await user.click(screen.getByRole("button", { name: `${t.clear} (${t.kinds.strength})` }));
  await waitFor(() => expect(screen.getByTestId("exercise-strength-1-state")).toHaveTextContent(t.noState));
  expect(writes(SESSION).at(-1)?.method).toBe("DELETE");
  expect(screen.getByLabelText(`${t.note} (${t.kinds.strength})`)).toHaveValue("");
  // Clear is still in the page and keyboard focus moved to the note, not lost to the body (WCAG 2.4.3).
  expect(screen.getByRole("button", { name: `${t.clear} (${t.kinds.strength})` })).toBeDisabled();
  expect(screen.getByLabelText(`${t.note} (${t.kinds.strength})`)).toHaveFocus();
});

// scenario: exercise-reporting::activity-declared-not-micro-managed
test("saving the activity profile reloads the day's sessions", async () => {
  const user = userEvent.setup();
  replies[`PUT ${PROFILE}`] = {
    status: 200,
    body: {
      strength: true,
      cardio: false,
      mobility: false,
      hiit: false,
      strength_cadence: null,
      cardio_cadence: null,
      mobility_cadence: null,
      start_date: null,
      updated_at: "2026-03-02T00:00:00+00:00",
    },
  };
  await openPage();
  await pickDay();
  await waitFor(() => expect(sent.some((s) => s.path === LIST && s.search === "?date=2026-03-05")).toBe(true));
  const before = sent.filter((s) => s.path === LIST).length;
  await user.click(screen.getByLabelText(t.kinds.strength));
  await user.click(screen.getByRole("button", { name: t.saveProfile }));
  await waitFor(() => expect(sent.filter((s) => s.path === LIST)).toHaveLength(before + 1));
});

// scenario: exercise-reporting::weekly-strength-session-logged
test("each of the four states is offered and sent as chosen", async () => {
  const user = userEvent.setup();
  replies[`GET ${LIST}`] = listOf(session(null));
  replies[`PUT ${SESSION}`] = { status: 200, body: session("done") };
  await openPage();
  await pickDay();
  await screen.findByTestId("exercise-strength-1-state");
  for (const state of ["done", "partial", "skipped", "missed"] as const) {
    expect(screen.getByRole("button", { name: `${t.states[state]} (${t.kinds.strength})` })).toBeEnabled();
  }
  await user.click(screen.getByRole("button", { name: `${t.states.done} (${t.kinds.strength})` }));
  await waitFor(() => expect(writes(SESSION)).toHaveLength(1));
  expect(writes(SESSION)[0].body).toEqual({ state: "done", note: null });
});

test("a session nobody marked shows 'no state', a marked one shows its stored state, and sessions of one kind are numbered", async () => {
  replies[`GET ${LIST}`] = listOf(session(null, "", 1), session("missed", "Travelling", 2));
  await openPage();
  await pickDay();
  await waitFor(() => expect(screen.getByTestId("exercise-strength-1-state")).toHaveTextContent(t.noState));
  expect(screen.getByTestId("exercise-strength-2-state")).toHaveTextContent(t.states.missed);
  expect(screen.getByLabelText(`${t.note} (${t.kinds.strength}, ${t.occurrence} 2)`)).toHaveValue("Travelling");
  expect(writes(SESSION)).toEqual([]);
});

test("a day with no planned session says so and offers nothing to mark", async () => {
  await openPage();
  await pickDay();
  expect(await screen.findByText(t.noSessions)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: new RegExp(t.states.done) })).toBeNull();
});

test("a failed read of the day says so and implies no state", async () => {
  replies[`GET ${LIST}`] = { status: 500, body: {} };
  await openPage();
  await pickDay();
  await waitFor(() => expect(screen.getAllByText(t.loadError).length).toBeGreaterThan(0));
  expect(screen.queryByTestId("exercise-strength-1-state")).toBeNull();
});

test("a refused or failed save is shown in the alert and the state is not changed", async () => {
  const user = userEvent.setup();
  replies[`GET ${LIST}`] = listOf(session(null));
  replies[`PUT ${SESSION}`] = { status: 400, body: { detail: "a day that has not come yet cannot be logged" } };
  await openPage();
  await pickDay();
  await screen.findByTestId("exercise-strength-1-state");
  await user.click(screen.getByRole("button", { name: `${t.states.skipped} (${t.kinds.strength})` }));
  expect(await screen.findByRole("alert")).toHaveTextContent("A day that has not come yet cannot be logged.");
  expect(screen.getByTestId("exercise-strength-1-state")).toHaveTextContent(t.noState);

  replies[`PUT ${SESSION}`] = { status: 404, body: {} };
  await user.click(screen.getByRole("button", { name: `${t.states.skipped} (${t.kinds.strength})` }));
  expect(await screen.findByText(t.notDue)).toBeInTheDocument();
});

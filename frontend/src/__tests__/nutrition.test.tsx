// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach, describe } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import NutritionPage from "@/app/nutrition/page";
import { nutritionStrings } from "@/lib/i18n";
import { refusalOf } from "@/lib/nutrition";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
// Calls to hold back until released, in order, per "METHOD path".
let holds: Record<string, Promise<void>[]> = {};
let sent: { method: string; path: string; body: unknown }[] = [];

const t = nutritionStrings.en;
const PLAN = "/api/protocols/nutrition/plan/";
const DAY = "/api/protocols/nutrition/adherence/2026-03-05/";
const LIST = "/api/protocols/nutrition/adherence/";
const TDEE = "/api/protocols/nutrition/tdee/";

const MISSING = {
  value: null,
  unit: null,
  formula: null,
  activity_level: null,
  missing: [
    { code: "formula_source", message: "No TDEE formula with a cited source is stored." },
    {
      code: "biological_profile",
      fields: ["sex", "height_cm"],
      message: "These parts of your biological profile are empty.",
    },
    { code: "activity_level", message: "No activity level is stored." },
  ],
};

beforeEach(() => {
  sent = [];
  holds = {};
  replies = {
    [`GET ${PLAN}`]: { status: 404, body: {} },
    [`GET ${LIST}`]: { status: 200, body: { from: "x", to: "y", days: [] } },
    [`GET ${TDEE}`]: { status: 200, body: MISSING },
  };
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    await holds[`${method} ${path}`]?.shift();
    const r = replies[`${method} ${path}`] ?? { status: method === "GET" ? 404 : 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const planPuts = () => sent.filter((s) => s.method === "PUT" && s.path === PLAN);
const dayWrites = () => sent.filter((s) => s.path === DAY && s.method !== "GET");

async function openForm() {
  render(<NutritionPage />);
  return screen.findByLabelText(t.pattern);
}

// scenario: nutrition-management::macro-split-recorded
test("the declared pattern, window and split are sent as typed and the saved plan is shown", async () => {
  const user = userEvent.setup();
  const saved = {
    pattern: "intermittent_fasting",
    window_start: "12:00",
    window_end: "20:00",
    carbohydrate_percent: "40.00",
    protein_percent: "30.00",
    fat_percent: "30.00",
    updated_at: "2026-03-05T10:00:00+00:00",
  };
  replies[`PUT ${PLAN}`] = { status: 200, body: saved };
  const pattern = await openForm();
  expect(screen.getByText(t.noPlan)).toBeInTheDocument();
  expect(pattern).toHaveValue("");
  await user.selectOptions(pattern, "intermittent_fasting");
  fireEvent.change(screen.getByLabelText(t.windowStart), { target: { value: "12:00" } });
  fireEvent.change(screen.getByLabelText(t.windowEnd), { target: { value: "20:00" } });
  await user.type(screen.getByLabelText(t.carbohydrate), "40");
  await user.type(screen.getByLabelText(t.protein), "30");
  await user.type(screen.getByLabelText(t.fat), "30");
  await user.click(screen.getByRole("button", { name: t.savePlan }));
  await screen.findByText(t.planSaved);
  expect(planPuts().map((p) => p.body)).toEqual([
    {
      pattern: "intermittent_fasting",
      window_start: "12:00",
      window_end: "20:00",
      carbohydrate_percent: "40",
      protein_percent: "30",
      fat_percent: "30",
    },
  ]);
  // The reply (backend-shaped "40.00") is what the form now shows.
  expect(screen.getByLabelText(t.carbohydrate)).toHaveValue("40.00");
  expect(screen.getByLabelText(t.protein)).toHaveValue("30.00");
  expect(screen.getByLabelText(t.fat)).toHaveValue("30.00");
  expect(screen.getByLabelText(t.windowStart)).toHaveValue("12:00");
  expect(screen.getByLabelText(t.windowEnd)).toHaveValue("20:00");
  expect(screen.getByLabelText(t.pattern)).toHaveValue("intermittent_fasting");
});

// scenario: nutrition-management::macro-split-recorded
test("a stored plan is loaded from the API and shown in the form", async () => {
  replies[`GET ${PLAN}`] = {
    status: 200,
    body: {
      pattern: "intermittent_fasting",
      window_start: "12:00",
      window_end: "20:00",
      carbohydrate_percent: "40.00",
      protein_percent: "30.00",
      fat_percent: "30.00",
      updated_at: "2026-03-05T10:00:00+00:00",
    },
  };
  const pattern = await openForm();
  expect(pattern).toHaveValue("intermittent_fasting");
  expect(screen.getByLabelText(t.carbohydrate)).toHaveValue("40.00");
  expect(screen.getByLabelText(t.protein)).toHaveValue("30.00");
  expect(screen.getByLabelText(t.fat)).toHaveValue("30.00");
  expect(screen.getByLabelText(t.windowStart)).toHaveValue("12:00");
  expect(screen.getByLabelText(t.windowEnd)).toHaveValue("20:00");
  expect(screen.queryByText(t.noPlan)).toBeNull();
});

test("the API's refusal of a split that does not add up is shown in the alert, and nothing is claimed saved", async () => {
  const user = userEvent.setup();
  const detail =
    "the carbohydrate, protein and fat shares must add up to 100 (they add up to 90)";
  replies[`PUT ${PLAN}`] = { status: 400, body: { detail } };
  const pattern = await openForm();
  await user.selectOptions(pattern, "conventional");
  await user.type(screen.getByLabelText(t.carbohydrate), "40");
  await user.type(screen.getByLabelText(t.protein), "30");
  await user.type(screen.getByLabelText(t.fat), "20");
  await user.click(screen.getByRole("button", { name: t.savePlan }));
  expect(await screen.findByRole("alert")).toHaveTextContent(detail);
  expect(screen.queryByText(t.planSaved)).toBeNull();
});

test("an empty window and split are sent as null, not as defaults", async () => {
  const user = userEvent.setup();
  replies[`PUT ${PLAN}`] = {
    status: 200,
    body: {
      pattern: "omad",
      window_start: null,
      window_end: null,
      carbohydrate_percent: null,
      protein_percent: null,
      fat_percent: null,
      updated_at: "2026-03-05T10:00:00+00:00",
    },
  };
  await user.selectOptions(await openForm(), "omad");
  await user.click(screen.getByRole("button", { name: t.savePlan }));
  await screen.findByText(t.planSaved);
  expect(planPuts()[0].body).toEqual({
    pattern: "omad",
    window_start: null,
    window_end: null,
    carbohydrate_percent: null,
    protein_percent: null,
    fat_percent: null,
  });
});

// scenario: nutrition-management::fasting-exception-logged
test("a deviated day is sent with its note; a day with no row shows 'no entry'; the day can be cleared", async () => {
  const user = userEvent.setup();
  replies[`GET ${PLAN}`] = {
    status: 200,
    body: {
      pattern: "intermittent_fasting",
      window_start: null,
      window_end: null,
      carbohydrate_percent: null,
      protein_percent: null,
      fat_percent: null,
      updated_at: "2026-03-05T10:00:00+00:00",
    },
  };
  replies[`PUT ${DAY}`] = {
    status: 200,
    body: {
      date: "2026-03-05",
      state: "deviated",
      note: "Ate at a family dinner",
      state_set_at: "2026-03-05T21:00:00+00:00",
    },
  };
  replies[`DELETE ${DAY}`] = { status: 204, body: null };
  await openForm();
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  expect(screen.queryByRole("button", { name: t.clearDay })).toBeNull();

  await user.type(screen.getByLabelText(t.note), "Ate at a family dinner");
  await user.click(screen.getByRole("button", { name: t.markDeviated }));
  await waitFor(() =>
    expect(screen.getByTestId("day-state")).toHaveTextContent(t.states.deviated),
  );
  expect(dayWrites().map((w) => w.body)).toEqual([
    { state: "deviated", note: "Ate at a family dinner" },
  ]);

  await user.click(screen.getByRole("button", { name: t.clearDay }));
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  expect(dayWrites().at(-1)?.method).toBe("DELETE");
  expect(screen.getByLabelText(t.note)).toHaveValue("");
});

test("a followed day is sent without a note, and the API's refusal (no plan) is shown", async () => {
  const user = userEvent.setup();
  replies[`PUT ${DAY}`] = {
    status: 400,
    body: { detail: "declare a nutrition plan before logging a day" },
  };
  await openForm();
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  await user.type(screen.getByLabelText(t.note), "ignored");
  await user.click(screen.getByRole("button", { name: t.markFollowed }));
  expect(await screen.findByText("declare a nutrition plan before logging a day")).toBeInTheDocument();
  expect(dayWrites().map((w) => w.body)).toEqual([{ state: "followed", note: null }]);
  expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry);
});

test("a failed read of a day says so and does not imply a state", async () => {
  replies[`GET ${DAY}`] = { status: 500, body: {} };
  await openForm();
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.loadError));
});

// scenario: nutrition-management::no-source-no-number
test("the TDEE panel shows no number, only the API's list of what is missing", async () => {
  const { container } = render(<NutritionPage />);
  const heading = await screen.findByRole("heading", { name: t.tdeeHeading });
  const panel = heading.closest("section") as HTMLElement;
  expect(await within(panel).findByText(t.tdeeNone)).toBeInTheDocument();
  const items = within(panel).getAllByRole("listitem").map((li) => li.textContent);
  expect(items).toEqual([
    "No TDEE formula with a cited source is stored.",
    `These parts of your biological profile are empty. ${t.tdeeFields} sex, height.`,
    "No activity level is stored.",
  ]);
  // No energy number, calorie value or food item anywhere on the page.
  const text = container.textContent ?? "";
  expect(text).not.toMatch(/kcal|calories?\b(?!\s+restriction)|\bkj\b/i);
  expect(panel.textContent ?? "").not.toMatch(/\d/);
});

test("a failed TDEE read says so and shows no number", async () => {
  replies[`GET ${TDEE}`] = { status: 500, body: {} };
  render(<NutritionPage />);
  const heading = await screen.findByRole("heading", { name: t.tdeeHeading });
  const panel = heading.closest("section") as HTMLElement;
  expect(await within(panel).findByText(t.loadError)).toBeInTheDocument();
});

test("the last 7 days are listed as stored, with 'no entry' for a day without a row", async () => {
  replies[`GET ${LIST}`] = {
    status: 200,
    body: {
      from: "2026-03-04",
      to: "2026-03-05",
      days: [
        { date: "2026-03-04", state: null, note: "", state_set_at: null },
        { date: "2026-03-05", state: "deviated", note: "Late dinner", state_set_at: "x" },
      ],
    },
  };
  render(<NutritionPage />);
  const heading = await screen.findByRole("heading", { name: t.recentHeading });
  const list = within(heading.closest("section") as HTMLElement);
  const items = await list.findAllByRole("listitem");
  expect(items.map((li) => li.textContent)).toEqual([
    `2026-03-04: ${t.noEntry}`,
    `2026-03-05: ${t.states.deviated} — Late dinner`,
  ]);
});

function hold(key: string): () => void {
  let release = () => {};
  (holds[key] ??= []).push(new Promise<void>((resolve) => (release = resolve)));
  return () => release();
}

test("the mark buttons stay disabled while the day is loading, so nothing is saved over a read", async () => {
  const user = userEvent.setup();
  const release = hold(`GET ${DAY}`);
  await openForm();
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.loading));
  const followed = screen.getByRole("button", { name: t.markFollowed });
  expect(followed).toBeDisabled();
  expect(screen.getByRole("button", { name: t.markDeviated })).toBeDisabled();
  await user.click(followed);
  expect(dayWrites()).toEqual([]);
  release();
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  expect(screen.getByRole("button", { name: t.markFollowed })).toBeEnabled();
});

test("a day read that resolves after the save does not overwrite the saved state and note", async () => {
  const user = userEvent.setup();
  const saved = { date: "2026-03-05", state: "deviated", note: "Late dinner", state_set_at: "x" };
  replies[`PUT ${DAY}`] = { status: 200, body: saved };
  await openForm();
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  await user.type(screen.getByLabelText(t.note), "Late dinner");
  const releasePut = hold(`PUT ${DAY}`);
  await user.click(screen.getByRole("button", { name: t.markDeviated }));
  // While the save is in flight the user leaves the day and comes back: a new read starts, and it
  // will answer from before the save.
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-06" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  const releaseRead = hold(`GET ${DAY}`);
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.loading));
  releasePut();
  await waitFor(() =>
    expect(screen.getByTestId("day-state")).toHaveTextContent(t.states.deviated),
  );
  releaseRead();
  await waitFor(() => expect(screen.getByText(t.daySaved)).toBeInTheDocument());
  expect(screen.getByTestId("day-state")).toHaveTextContent(t.states.deviated);
  expect(screen.getByLabelText(t.note)).toHaveValue("Late dinner");
});

test("a save that finishes after the user moved to another day does not show on that day", async () => {
  const user = userEvent.setup();
  replies[`PUT ${DAY}`] = {
    status: 200,
    body: { date: "2026-03-05", state: "followed", note: "", state_set_at: "x" },
  };
  await openForm();
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-05" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  const releasePut = hold(`PUT ${DAY}`);
  await user.click(screen.getByRole("button", { name: t.markFollowed }));
  fireEvent.change(screen.getByLabelText(t.day), { target: { value: "2026-03-06" } });
  await waitFor(() => expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry));
  releasePut();
  await waitFor(() => expect(screen.getByText(t.daySaved)).toBeInTheDocument());
  expect(screen.getByTestId("day-state")).toHaveTextContent(t.noEntry);
});

describe("known refusals are shown in plain words with the labels the user sees", () => {
  const plain = (detail: string) => refusalOf({ detail });
  test("no pattern", () => {
    expect(plain("pattern must be one of omad, calorie_restriction")).toBe("Choose an eating pattern.");
  });
  test("partial split", () => {
    expect(
      plain("give all of carbohydrate_percent, protein_percent, fat_percent, or none"),
    ).toBe("Give all three shares (Carbohydrate, Protein, Fat), or leave all empty.");
  });
  test("negative share", () => {
    expect(plain("protein_percent must not be negative")).toBe("Protein must not be negative.");
  });
  test("missing window start or end", () => {
    expect(plain("give both window_start and window_end, or neither")).toBe(
      "Give both eating window times, or leave both empty.",
    );
  });
  test("equal window times and a bad time", () => {
    expect(plain("window_start and window_end must differ")).toBe(
      "The eating window must start and end at different times.",
    );
    expect(plain('window_end must be a 24-hour time such as "12:00"')).toBe(
      "Eating window ends must be a time such as 12:00.",
    );
  });
  test("any other text is shown as received", () => {
    expect(plain("something else")).toBe("something else");
    expect(refusalOf({ note: ["too long"] })).toBe("note: too long");
  });
});

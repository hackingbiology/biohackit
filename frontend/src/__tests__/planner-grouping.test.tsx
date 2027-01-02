// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// Within how many days tests are grouped, on the planner page (M05 b10 part 3a). The plan is the invented example.
import { beforeEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import axe from "axe-core";
import { readFileSync } from "fs";
import { join } from "path";
import { PlannerView } from "@/components/planner/PlannerView";
import type { Plan } from "@/lib/planner";
import { plannerStrings } from "@/lib/planner-strings";

const PLAN: Plan = JSON.parse(
  readFileSync(join(__dirname, "..", "..", "..", "backend/tests/fixtures/m05/plan.json"), "utf8"),
);
/** The same plan after a choice: the test that was "Planned" is now "Coming up". */
const NEXT: Plan = {
  ...PLAN,
  items: PLAN.items.map((i) => (i.status === "planned" ? { ...i, status: "coming_up" } : i)),
};
const t = plannerStrings.en;
const NAME = "Group tests due within days";

type Reply = [status: number, body?: unknown];
interface Sent {
  call: string;
  body?: unknown;
  csrf?: string;
}
let sent: Sent[];

/** Each request takes the next answer of its list; the last one stays. Status 0: the server is not reached. */
function server(answers: { plan?: Reply[]; GET?: Reply[]; PUT?: Reply[] }) {
  const lists = { plan: [[200, PLAN]] as Reply[], GET: [[200, { window_days: null }]] as Reply[], PUT: [], ...answers };
  sent = [];
  global.fetch = jest.fn(async (url: string, init: RequestInit) => {
    const method = init.method as "GET" | "PUT";
    const key = new URL(url).pathname === "/api/planner/plan/" ? "plan" : method;
    const headers = init.headers as Record<string, string>;
    sent.push(
      key === "PUT" ? { call: key, body: JSON.parse(init.body as string), csrf: headers["X-CSRFToken"] } : { call: key },
    );
    const list = lists[key] as Reply[];
    const [status, body] = list.length > 1 ? (list.shift() as Reply) : list[0];
    if (status === 0) throw new TypeError("offline");
    return { status, json: async () => body };
  }) as unknown as typeof fetch;
}

const box = () => screen.getByRole("textbox") as HTMLInputElement;
const part = () => within(screen.getByRole("region", { name: t.grouping }));
const calls = () => sent.map((s) => s.call);

async function open(answers: Parameters<typeof server>[0] = {}) {
  server(answers);
  const view = render(<PlannerView />);
  await screen.findByRole("textbox");
  return view;
}

function save(text: string, button = t.save) {
  fireEvent.change(box(), { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: button }));
}

/** The plan of the example is on the page, as it was. */
function expectOldPlan() {
  expect(screen.getByRole("table")).toBeVisible();
  expect(within(screen.getByRole("table")).getAllByText(t.statuses.planned)).toHaveLength(1);
}

beforeEach(() => {
  jest.restoreAllMocks();
  jest.spyOn(window.navigator, "languages", "get").mockReturnValue(["en"]);
  document.cookie = "csrftoken=test-token";
  window.history.replaceState(null, "", "/planner");
});

describe("what the field shows", () => {
  test("not chosen: an empty field, the invitation, and what the number does today", async () => {
    await open();
    expect(box()).toHaveValue("");
    expect(box()).toHaveAccessibleName(NAME);
    expect(box()).toHaveAttribute("inputmode", "numeric");
    expect(part().getByText("Choose a number of days to have fewer blood draws.")).toBeVisible();
    expect(box()).toHaveAccessibleDescription(
      "A test is only ever brought forward, never put off. For now, this number only decides which tests are called " +
        "“Coming up”. This page does not propose blood draws yet.",
    );
    expect(calls()).toEqual(["plan", "GET"]);
  });

  test.each([0, 14])("a stored %s is shown, without the invitation", async (days) => {
    await open({ GET: [[200, { window_days: days }]] });
    expect(box()).toHaveValue(String(days));
    expect(part().queryByText(t.groupNotChosen)).toBeNull();
  });

  test("the field and the button are at least 44 px high", async () => {
    await open();
    for (const control of [box(), screen.getByRole("button", { name: t.save })]) expect(control).toHaveClass("min-h-11");
  });

  test.each([
    ["it", "Raggruppa gli esami previsti entro giorni", "«In arrivo»"],
    ["zh", "把 天内到期的检查归为一组", "“即将到来”"],
  ] as ["it" | "zh", string, string][])("in %s every word of the part is there", async (locale, name, status) => {
    jest.spyOn(window.navigator, "languages", "get").mockReturnValue([locale]);
    await open({ plan: [[200, PLAN], [200, NEXT]], PUT: [[200, { window_days: 7 }]] });
    const words = plannerStrings[locale];
    expect(box()).toHaveAccessibleName(name);
    expect(screen.getByRole("region", { name: words.grouping })).toHaveTextContent(words.groupNotChosen);
    expect(box().getAttribute("aria-describedby")).toBe("planner-days-help");
    expect(document.getElementById("planner-days-help")).toHaveTextContent(status);
    save("x", words.save);
    expect(screen.getByRole("alert")).toHaveTextContent(words.groupError);
    save("7", words.save);
    expect(await screen.findByText(words.saved)).toBeVisible();
    for (const key of ["groupWithin", "groupFailed", "saving", "saveFailed", "savedOldPlan"] as const) {
      expect(words[key]).not.toBe(t[key]);
      expect(words[key]).not.toBe("");
    }
  });
});

describe("saving", () => {
  // scenario: measurement-planning::the-grouping-choice-is-kept
  test("the number is sent, the plan is read again and the result is announced", async () => {
    await open({ plan: [[200, PLAN], [200, NEXT]], PUT: [[200, { window_days: 30 }]] });
    expectOldPlan();
    save(" 030 ");
    expect(part().getByRole("status")).toHaveTextContent(t.saving);
    expect(screen.getByRole("table")).toBeVisible();
    await waitFor(() => expect(part().getByRole("status")).toHaveTextContent(t.saved));
    expect(calls()).toEqual(["plan", "GET", "PUT", "plan"]);
    expect(sent[2]).toEqual({ call: "PUT", body: { window_days: 30 }, csrf: "test-token" });
    expect(within(screen.getByRole("table")).queryByText(t.statuses.planned)).toBeNull();
    expect(box()).toHaveValue("30");
    expect(part().queryByText(t.groupNotChosen)).toBeNull();
    fireEvent.change(box(), { target: { value: "3" } });
    expect(part().getByRole("status")).toBeEmptyDOMElement();
  });

  test.each(["0", "366"])("%s is accepted", async (text) => {
    await open({ PUT: [[200, { window_days: Number(text) }]] });
    save(text);
    expect(await screen.findByText(t.saved)).toBeVisible();
    expect(sent[2].body).toEqual({ window_days: Number(text) });
  });

  test("a second press while the first is being saved sends nothing", async () => {
    await open({ PUT: [[200, { window_days: 7 }]] });
    save("7");
    fireEvent.click(screen.getByRole("button", { name: t.save }));
    expect(await screen.findByText(t.saved)).toBeVisible();
    expect(calls()).toEqual(["plan", "GET", "PUT", "plan"]);
  });

  test.each(["", " ", "-1", "367", "1.5", "1,5", "1e2", "7 days", "٧"])("'%s' is refused beside the field", async (text) => {
    await open();
    save(text);
    expect(part().getByRole("alert")).toHaveTextContent("Give a whole number of days, 0 to 366.");
    expect(box()).toBeInvalid();
    expect(box()).toHaveFocus();
    expect(box().getAttribute("aria-describedby")?.split(" ")).toContain(part().getByRole("alert").id);
    expect(box()).toHaveValue(text);
    expect(calls()).toEqual(["plan", "GET"]);
    fireEvent.change(box(), { target: { value: "5" } });
    expect(screen.queryByRole("alert")).toBeNull();
    expect(box()).toBeValid();
  });

  test("a refusal of the server has the same words, not those of the API", async () => {
    await open({ PUT: [[400, { window_days: "for developers" }]] });
    save("7");
    expect(await screen.findByRole("alert")).toHaveTextContent(t.groupError);
    expect(screen.queryByText(/for developers/)).toBeNull();
    expect(box()).toBeInvalid();
    expect(box()).toHaveValue("7");
    expectOldPlan();
  });

  test.each([
    ["429", [429, { detail: "x" }], t.tooMany],
    ["401", [401, { detail: "x" }], t.signedOut],
    ["403", [403, { detail: "x" }], t.saveFailed],
    ["500", [500, null], t.saveFailed],
    ["an answer of another shape", [200, {}], t.saveFailed],
    ["no network", [0], t.saveFailed],
  ] as [string, Reply, string][])("%s says so, keeps the typed text and the plan", async (_name, reply, words) => {
    await open({ GET: [[200, { window_days: 3 }]], PUT: [reply, [200, { window_days: 7 }]] });
    save("7");
    expect(await screen.findByRole("alert")).toHaveTextContent(words);
    expect(box()).toHaveValue("7");
    expect(box()).toBeValid();
    expectOldPlan();
    expect(calls()).toEqual(["plan", "GET", "PUT"]);
    fireEvent.click(screen.getByRole("button", { name: t.save }));
    expect(await screen.findByText(t.saved)).toBeVisible();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  test.each([
    ["500", [500, null], t.failed],
    ["429", [429, {}], t.tooMany],
    ["no network", [0], t.failed],
  ] as [string, Reply, string][])("saved, but the plan is not read again (%s): the page says both", async (_name, reply, words) => {
    await open({ plan: [[200, PLAN], reply, [200, NEXT]], PUT: [[200, { window_days: 30 }]] });
    save("30");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(t.savedOldPlan);
    expect(alert).toHaveTextContent(words);
    expect(screen.queryByText(t.saved)).toBeNull();
    expectOldPlan();
    fireEvent.change(box(), { target: { value: "31" } });
    expect(screen.getByRole("alert")).toBeVisible();
    fireEvent.click(within(alert).getByRole("button", { name: t.retry }));
    expect(await screen.findByText(t.saved)).toHaveFocus();
    expect(calls()).toEqual(["plan", "GET", "PUT", "plan", "plan"]);
    expect(within(screen.getByRole("table")).queryByText(t.statuses.planned)).toBeNull();
  });

  test("signed out between the two: the page leads to the sign-in page", async () => {
    await open({ plan: [[200, PLAN], [401, {}]], PUT: [[200, { window_days: 30 }]] });
    save("30");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(t.savedOldPlan);
    expect(within(alert).getByRole("link", { name: t.signIn })).toHaveAttribute("href", "/sign-in?next=%2Fplanner");
    expectOldPlan();
  });
});

describe("the setting cannot be read", () => {
  test.each([
    ["500", [500, null], t.groupFailed],
    ["400", [400, {}], t.groupFailed],
    ["429", [429, {}], t.tooMany],
    ["an answer of another shape", [200, { window_days: "7" }], t.groupFailed],
    ["no network", [0], t.groupFailed],
  ] as [string, Reply, string][])("%s: the page says so, shows the plan and can try again", async (_name, reply, words) => {
    server({ GET: [reply, [200, { window_days: 9 }]] });
    render(<PlannerView />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(words);
    expectOldPlan();
    expect(screen.queryByRole("textbox")).toBeNull();
    fireEvent.click(within(alert).getByRole("button", { name: t.retry }));
    expect(screen.getByRole("heading", { name: t.grouping })).toHaveFocus();
    expect(await screen.findByRole("textbox")).toHaveValue("9");
    expect(calls()).toEqual(["plan", "GET", "GET"]);
  });

  test("401 leads to the sign-in page", async () => {
    server({ GET: [[401, {}]] });
    render(<PlannerView />);
    expect(await screen.findByRole("link", { name: t.signIn })).toBeVisible();
    expectOldPlan();
  });
});

test("axe finds nothing on the field, with and without its error", async () => {
  const { container } = await open();
  const faults = async () => {
    const { violations } = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
    return violations.map((v) => v.id);
  };
  expect(await faults()).toEqual([]);
  save("x");
  expect(screen.getByRole("alert")).toBeVisible();
  expect(await faults()).toEqual([]);
});

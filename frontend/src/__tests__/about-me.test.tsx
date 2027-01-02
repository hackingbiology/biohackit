// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// The page About me (MVP1 1.2 part 1): every state in the three languages. All data are invented.
import { afterEach, beforeEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import AboutMePage from "@/app/about-me/page";
import MorePage from "@/app/more/page";
import SettingsPage from "@/app/settings/page";
import type { AboutField, Refusal } from "@/lib/about";
import { aboutStrings } from "@/lib/about-strings";
import type { Locale } from "@/lib/i18n";
import { loadFixture } from "../../e2e/routes";

const LOCALES: Locale[] = ["en", "it", "zh"];
const EMPTY = { date_of_birth: null, sex: "", height_cm: null };
const GIVEN = { date_of_birth: "1990-01-31", sex: "F", height_cm: "170.5" };

type Reply = [status: number, body?: unknown];
let sent: unknown[];

/** The answers of the route, in order. Status 0: no answer. `demo`: the status of the demo route, 404 outside a demo. */
function server(replies: Reply[], demo = 404) {
  sent = [];
  global.fetch = jest.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith("/api/demo/personas")) {
      if (demo === 0) throw new TypeError("offline");
      return { ok: demo < 400, status: demo, json: async () => [] };
    }
    if (!url.endsWith("/api/me/about")) return { ok: false, status: 404, json: async () => null };
    if (init?.method === "PATCH") sent.push(JSON.parse(String(init.body)));
    const [status, body] = replies.shift() as Reply;
    if (status === 0) throw new TypeError("offline");
    return { ok: status < 400, status, json: async () => body };
  }) as unknown as typeof fetch;
}

function speak(locale: Locale) {
  jest.spyOn(window.navigator, "languages", "get").mockReturnValue([locale]);
  return aboutStrings[locale];
}

async function open(replies: Reply[], locale: Locale = "en") {
  const t = speak(locale);
  server(replies);
  render(<AboutMePage />);
  await screen.findByRole("button", { name: t.save });
  expect(document.body).toHaveFocus(); // the first load does not move the focus
  return t;
}

const type = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));

/** The message is shown, and it has the focus. */
async function alertSays(words: string) {
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent(words);
  await waitFor(() => expect(alert).toHaveFocus());
  return alert;
}

beforeEach(() => void speak("en"));
afterEach(() => void jest.restoreAllMocks());

describe.each(LOCALES)("in %s", (locale) => {
  // scenario: accounts-and-profiles::a-person-gives-birth-date-sex-and-height
  test("nothing given, then the three fields are saved and shown", async () => {
    const t = await open([[200, EMPTY], [200, GIVEN]], locale);
    expect(screen.getByRole("heading", { level: 1, name: t.title })).toBeVisible();
    expect(screen.getByRole("main")).toHaveAttribute("lang", locale);
    expect(screen.getByText(t.nothingGiven)).toBeVisible();
    expect(await screen.findByText(t.notDemo)).toBeVisible();
    for (const [label, why] of [[t.birth, t.birthWhy], [t.sex, t.sexWhy], [t.height, t.heightWhy]]) {
      expect(screen.getByLabelText(label)).toHaveAccessibleDescription(why);
    }
    expect(screen.getAllByRole("option").map((o) => o.textContent)).toEqual(
      ["", "F", "M", "I", "X", "N"].map((value) => t.sexes[value as keyof typeof t.sexes]),
    );

    type(t.birth, "1990-01-31");
    type(t.sex, "F");
    type(t.height, " 170,5 ");
    press(t.save);

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.saved));
    expect(screen.getByRole("status")).toHaveFocus();
    expect(sent).toEqual([GIVEN]);
    expect(screen.getByLabelText(t.height)).toHaveValue("170.5");
    expect(screen.queryByText(t.nothingGiven)).toBeNull();
  });

  // scenario: accounts-and-profiles::a-value-that-cannot-be-stored-is-refused-beside-its-field
  test.each([
    ["date_of_birth", "birth", "date_invalid", "0000-00-00"],
    ["date_of_birth", "birth", "date_in_future", "2999-01-01"],
    ["sex", "sex", "sex_unknown", "M"],
    ["height_cm", "height", "height_invalid", "tall"],
    ["height_cm", "height", "height_does_not_fit", "170.55"],
  ] as [AboutField, "birth" | "sex" | "height", Refusal, string][])("a refused %s (%s, %s) is beside its field and what was typed stays", async (field, name, code, value) => {
    const t = await open([[200, EMPTY], [400, { code, field }]], locale);
    type(t[name], value);
    const typed = (screen.getByLabelText(t[name]) as HTMLInputElement).value;
    // jsdom empties a date that does not exist, as a browser does: then another field is sent too.
    if (typed === "") type(t.height, "170");
    press(t.save);

    const alert = await alertSays(t.refusals[code]);
    const input = screen.getByLabelText(t[name]);
    expect(input.parentElement).toContainElement(alert);
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription(expect.stringContaining(t.refusals[code]));
    expect(input).toHaveValue(typed);
    expect(document.querySelectorAll("[aria-invalid='true']")).toHaveLength(1);
  });

  test.each([
    ["signIn", [401, { detail: "x" }]],
    ["refused", [403, { detail: "x" }]],
    ["refused", [400, { code: "unknown_field", field: "x" }]],
    ["tooFast", [429, { detail: "x" }]],
    ["uncertain", [500, null]],
    ["uncertain", [200, { unexpected: true }]],
    ["uncertain", [0]],
  ] as [("signIn" | "refused" | "tooFast" | "uncertain"), Reply][])("a save with %s %j keeps what was typed", async (kind, reply) => {
    const t = await open([[200, GIVEN], reply], locale);
    type(t.height, "171");
    press(t.save);
    await alertSays(t[kind]);
    expect(screen.getByLabelText(t.height)).toHaveValue("171");
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
    const link = screen.queryByRole("link", { name: t.signInLink });
    if (kind === "signIn") expect(link).toHaveAttribute("href", "/sign-in?next=/about-me");
    else expect(link).toBeNull();
  });

  test.each([
    ["loadFailed", [500, null]],
    ["loadFailed", [0]],
    ["tooFast", [429, { detail: "x" }]],
    ["signIn", [401, { detail: "x" }]],
  ] as ["loadFailed" | "tooFast" | "signIn", Reply][])("loading, then %s %j, then another try", async (kind, reply) => {
    const t = speak(locale);
    server([reply, [200, GIVEN]]);
    render(<AboutMePage />);
    expect(await screen.findByText(t.loading)).toBeVisible();
    await alertSays(t[kind]);
    expect(screen.queryByRole("button", { name: t.save })).toBeNull();
    press(t.retry);
    expect(await screen.findByLabelText(t.height)).toHaveValue("170.5");
    expect(screen.queryByRole("alert")).toBeNull();
    await waitFor(() => expect(screen.getByLabelText(t.birth)).toHaveFocus());
  });

  test("on a demo site it asks not to write one's own data", async () => {
    const t = speak(locale);
    server([[200, GIVEN]], 200);
    render(<AboutMePage />);
    expect(await screen.findByText(t.demo)).toBeVisible();
    expect(screen.queryByText(t.notDemo)).toBeNull();
  });

  test.each([0, 429, 500])("when the demo check fails (%s) it does not say that only the person sees the data", async (status) => {
    const t = speak(locale);
    server([[200, GIVEN]], status);
    render(<AboutMePage />);
    expect(await screen.findByText(t.unknown)).toBeVisible();
    expect(screen.queryByText(t.notDemo)).toBeNull();
  });

  test("a save without a change sends nothing", async () => {
    const t = await open([[200, GIVEN]], locale);
    press(t.save);
    expect(screen.getByRole("status")).toHaveTextContent(t.unchanged);
    expect(sent).toEqual([]);
    type(t.height, "171");
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });

  test("More and Settings lead to the page", async () => {
    const t = speak(locale);
    server([]);
    for (const Page of [MorePage, SettingsPage]) {
      const { unmount } = render(<Page />);
      expect(await screen.findByRole("link", { name: t.title })).toHaveAttribute("href", "/about-me");
      unmount();
    }
  });
});

// scenario: accounts-and-profiles::a-field-left-empty-stays-unknown
test("an emptied field is cleared, and only the changed fields are sent", async () => {
  const t = await open([[200, GIVEN], [200, { ...EMPTY, sex: "F" }]]);
  type(t.birth, "");
  type(t.height, "  ");
  press(t.save);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.saved));
  expect(sent).toEqual([{ date_of_birth: null, height_cm: null }]);
  expect(screen.getByLabelText(t.birth)).toHaveValue("");
});

// scenario: accounts-and-profiles::a-field-left-empty-stays-unknown
test("'Prefer not to say' is shown as an answer, and 'Not given' as none", async () => {
  const t = await open([[200, { ...EMPTY, sex: "N" }], [200, EMPTY]]);
  expect(screen.getByLabelText(t.sex)).toHaveDisplayValue(t.sexes.N);
  expect(screen.queryByText(t.nothingGiven)).toBeNull();
  type(t.sex, "");
  press(t.save);
  expect(await screen.findByText(t.nothingGiven)).toBeVisible();
  expect(sent).toEqual([{ sex: null }]);
  expect(screen.getByLabelText(t.sex)).toHaveDisplayValue(t.sexes[""]);
});

test("half a date, which a browser gives as empty, does not clear the field", async () => {
  const t = await open([[200, GIVEN]]);
  const input = screen.getByLabelText(t.birth);
  Object.defineProperty(input, "validity", { value: { badInput: true } });
  press(t.save);
  await alertSays(t.refusals.date_invalid);
  screen.getByRole("button", { name: t.save }).focus();
  press(t.save);
  await alertSays(t.refusals.date_invalid);
  expect(sent).toEqual([]);
});

test("after a lost answer the next save sends every field", async () => {
  const t = await open([[200, GIVEN], [0], [200, GIVEN]]);
  type(t.height, "171");
  press(t.save);
  await alertSays(t.uncertain);
  type(t.height, "170.5");
  press(t.save);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.saved));
  expect(sent).toEqual([{ height_cm: "171" }, GIVEN]);
});

test("a whole height is shown without its zero, and a height is not changed by being shown", async () => {
  const t = await open([[200, { ...GIVEN, height_cm: "170.0" }]]);
  expect(screen.getByLabelText(t.height)).toHaveValue("170");
  press(t.save);
  expect(sent).toEqual([]);
});

test("the answer of the mobile gate fills the form", async () => {
  const [{ status, body }] = loadFixture("about-me.json");
  const t = await open([[status, body]]);
  expect(screen.getByLabelText(t.sex)).toHaveDisplayValue(t.sexes.N);
});

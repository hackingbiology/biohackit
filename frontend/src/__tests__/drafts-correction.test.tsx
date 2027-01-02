// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { Draft } from "@/lib/drafts";
import { draftsStrings, type DraftsText } from "@/lib/drafts-strings";
import type { Locale } from "@/lib/i18n";
import { loadFixture } from "../../e2e/routes";

const [, ONE, MARKERS] = loadFixture("drafts.json").map((r) => r.body);
const DRAFT = ONE as Draft;
const LOCALES: Locale[] = ["en", "it", "zh"];
const LINE = "/api/drafts/7/lines/";

type Reply = [status: number, body?: unknown];
let sent: unknown[];
let t: DraftsText;

/** The draft is read from `reads` in order, the last one again and again; the list from `lists` in the same way. */
async function review(replies: Reply[], { locale = "en" as Locale, reads = [[200, DRAFT]] as Reply[], lists = [[200, MARKERS]] as Reply[] } = {}) {
  t = draftsStrings[locale];
  jest.spyOn(window.navigator, "languages", "get").mockReturnValue([locale]);
  const next = (queue: Reply[]) => (queue.length > 1 ? queue.shift() : queue[0]) as Reply;
  sent = [];
  global.fetch = jest.fn(async (url: string, init: RequestInit) => {
    const path = new URL(url).pathname;
    if (init.method !== "GET") sent.push([init.method, path, JSON.parse(String(init.body))]);
    const [status, body] = init.method !== "GET" ? (replies.shift() as Reply) : next(path.endsWith("/markers/") ? lists : reads);
    if (status === 0) throw new TypeError("offline");
    return { status, json: async () => body };
  }) as unknown as typeof fetch;
  const { default: Page } = await import("@/app/drafts/review/page");
  render(<Page />);
  await screen.findByText(t.reviewIntro);
}

const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const titleOf = (name: string) => t.correctLine.replace("{name}", name);
const openForm = (name: string) => press(titleOf(name));
const form = (name: string) => within(screen.getByRole("form", { name: titleOf(name) }));
const write = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const changed = (id: number, more: object): Draft => ({
  ...DRAFT, version: 4, lines: DRAFT.lines.map((l) => (l.id === id ? { ...l, ...more } : l)),
});

beforeEach(() => window.history.pushState({}, "", "/drafts/review?id=7"));

// scenario: agent-access::a-person-corrects-a-line-on-the-page
test.each(LOCALES)("a value is sent as typed, and the page says that the ticks are gone (%s)", async (locale) => {
  const values = { name: "Marker B", value: " 2,5", unit: "unit-b" };
  await review([[200, changed(6, { values })]], { locale });
  fireEvent.click(screen.getByRole("checkbox", { name: t.choose.replace("{name}", "Marker A") }));
  openForm("Marker B");
  await form("Marker B").findByRole("combobox");
  expect(screen.getByLabelText(t.codes.name)).toHaveFocus();
  write(t.codes.value, " 2,5");
  press(t.saveCorrection);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.corrected));
  expect(sent).toEqual([["PATCH", `${LINE}6/`, { version: 3, values: { value: " 2,5" } }]]);
  expect(screen.getByRole("status")).toHaveFocus();
  expect(screen.queryByRole("checkbox", { checked: true })).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
});

// scenario: agent-access::a-person-corrects-a-line-on-the-page
test("a report has its date and laboratory; products and profile have no form", async () => {
  await review([[200, changed(4, {})]]);
  const names = screen.getAllByRole("button", { name: /^Correct / }).map((b) => b.textContent);
  expect(names).toEqual(["Blood test report 1", "Marker A", "Marker B", "Marker C"].map(titleOf));
  openForm("Blood test report 1");
  expect(screen.getByLabelText(t.codes.sample_date)).toHaveAccessibleDescription(t.dateHint);
  expect(screen.queryByRole("combobox")).toBeNull();
  write(t.codes.sample_date, "2026-01");
  write(t.codes.laboratory, "Laboratory L");
  press(t.saveCorrection);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.corrected));
  expect(sent).toEqual([["PATCH", `${LINE}4/`, { version: 3, values: { sample_date: "2026-01", laboratory: "Laboratory L" } }]]);
});

// scenario: agent-access::a-person-chooses-the-marker-of-a-result
test.each(LOCALES)("the list starts at not chosen, and only the chosen code is sent (%s)", async (locale) => {
  await review([[200, changed(6, { biomarker: { loinc_code: "0000-A", name: "Marker A" } })]], { locale });
  openForm("Marker B");
  const list = await screen.findByRole("combobox", { name: t.codes.loinc_code });
  expect(list).toHaveValue("");
  expect(list).toHaveDisplayValue(t.notChosen);
  expect(list).toHaveAccessibleDescription(t.markerHint);
  expect(within(list).getAllByRole("option")).toHaveLength(3);
  within(list).getByRole("option", { name: "Marker A (0000-A)" });
  press(t.saveCorrection);
  expect(await screen.findByRole("alert")).toHaveTextContent(t.nothingChanged);
  expect(sent).toEqual([]);
  fireEvent.change(list, { target: { value: "0000-A" } });
  press(t.saveCorrection);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.corrected));
  expect(sent).toEqual([["PATCH", `${LINE}6/`, { version: 3, loinc_code: "0000-A" }]]);
});

test("a line that has a marker says which one, and the list still starts at not chosen", async () => {
  await review([]);
  openForm("Marker A");
  const list = await screen.findByRole("combobox");
  expect(list).toHaveValue("");
  expect(list).toHaveAccessibleDescription(t.markerNow.replace("{name}", "Marker A"));
});

const REFUSALS: [string, Reply, (words: DraftsText) => string][] = [
  ["signed out", [401, { detail: "x" }], (w) => w.signIn],
  ["429", [429, { detail: "x" }], (w) => w.tooFast],
  ["no answer", [0], (w) => w.lineUncertain],
  ["not there", [404, { detail: "x" }], (w) => w.notFound],
  ["no usable answer", [200, {}], (w) => w.lineUncertain],
  ["version changed", [409, { code: "version_changed" }], (w) => w.lineChanged],
  ["expired", [409, { code: "expired" }], (w) => w.lineExpired],
  ["already confirmed", [409, { code: "already_confirmed" }], (w) => w.lineSaved],
];

// scenario: agent-access::a-refused-correction-keeps-what-was-typed
test.each(LOCALES.flatMap((locale) => REFUSALS.map((row) => [locale, ...row] as const)))(
  "%s, %s: the form says why and keeps the text", async (locale, _name, reply, words) => {
    await review([reply], { locale });
    openForm("Marker B");
    write(t.codes.unit, "typed unit");
    press(t.saveCorrection);
    const message = await screen.findByRole("alert");
    expect(message).toHaveTextContent(`${words(t)} ${t.stillThere}`);
    await waitFor(() => expect(message).toHaveFocus());
    expect(screen.getByLabelText(t.codes.unit)).toHaveValue("typed unit");
  },
);

// scenario: agent-access::a-refused-correction-keeps-what-was-typed
test.each(LOCALES)("a refusal names its place and is tied to the field (%s)", async (locale) => {
  const replies: Reply[] = [
    [400, { code: "too_long", path: "values.value" }],
    [400, { code: "unknown_marker", path: "loinc_code" }],
  ];
  await review(replies, { locale });
  openForm("Marker B");
  const list = await screen.findByRole("combobox");
  write(t.codes.value, "9");
  fireEvent.change(list, { target: { value: "0000-A" } });
  press(t.saveCorrection);
  const message = await screen.findByRole("alert");
  expect(message).toHaveTextContent(`${t.codes.too_long} ${t.where.replace("{place}", t.codes.value)}`);
  const value = screen.getByLabelText(t.codes.value);
  expect(value).toBeInvalid();
  expect(value).toHaveAccessibleDescription(message.textContent ?? "");
  expect(list).toBeValid();
  press(t.saveCorrection);
  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(t.codes.unknown_marker));
  expect(list).toBeInvalid();
  expect(value).toBeValid();
  expect([value, list].map((field) => (field as HTMLInputElement).value)).toEqual(["9", "0000-A"]);
});

// scenario: agent-access::a-refused-correction-keeps-what-was-typed
test("after a change elsewhere only the typed field is sent, on the version read again", async () => {
  const values = { name: "Marker B", value: "3", unit: "unit-b" };
  const now = changed(6, { values });
  await review([[409, { code: "version_changed" }], [200, now]], { reads: [[200, DRAFT], [200, now]] });
  openForm("Marker B");
  write(t.codes.unit, "typed unit");
  press(t.saveCorrection);
  expect(await screen.findByRole("alert")).toHaveTextContent(t.lineChanged);
  expect(screen.getByLabelText(t.codes.value)).toHaveValue("3");
  press(t.saveCorrection);
  await waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toEqual(["PATCH", `${LINE}6/`, { version: 4, values: { unit: "typed unit" } }]);
  await screen.findByText(t.corrected);
});

// scenario: agent-access::a-refused-correction-keeps-what-was-typed
test("when the draft expired or the line was saved meanwhile, the text stays but cannot be sent", async () => {
  const confirmation = { id: 3, confirmed_at: "2026-01-02T09:00:00Z", undo_until: "2026-01-03T09:00:00Z" };
  for (const [code, now] of [["expired", { ...DRAFT, state: "expired" }], ["already_confirmed", changed(6, { confirmation })]] as const) {
    await review([[409, { code }]], { reads: [[200, DRAFT], [200, now]] });
    openForm("Marker B");
    write(t.codes.value, "9");
    press(t.saveCorrection);
    await screen.findByRole("alert");
    expect(screen.getByLabelText(t.codes.value)).toHaveValue("9");
    expect(screen.queryByRole("button", { name: t.saveCorrection })).toBeNull();
    press(t.cancel);
    expect(screen.queryByRole("button", { name: titleOf("Marker B") })).toBeNull();
    cleanup();
  }
});

// scenario: agent-access::a-refused-correction-keeps-what-was-typed
test("after a lost answer the draft is read again, so a correction that was stored is seen and not sent twice", async () => {
  const now = changed(6, { values: { name: "Marker B", value: "9", unit: "unit-b" } });
  await review([[0], [200, now]], { reads: [[200, DRAFT], [200, now]] });
  fireEvent.click(screen.getByRole("checkbox", { name: t.choose.replace("{name}", "Marker A") }));
  openForm("Marker B");
  write(t.codes.value, "9");
  press(t.saveCorrection);
  expect(await screen.findByRole("alert")).toHaveTextContent(t.lineUncertain);
  expect(document.getElementById("value-6")).toHaveTextContent("9");
  expect(screen.queryByRole("checkbox", { checked: true })).toBeNull();
  expect(screen.getByLabelText(t.codes.value)).toHaveValue("9");
  press(t.saveCorrection);
  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(t.nothingChanged));
  expect(sent).toHaveLength(1);
  write(t.codes.unit, "typed unit");
  press(t.saveCorrection);
  await waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toEqual(["PATCH", `${LINE}6/`, { version: 4, values: { unit: "typed unit" } }]);
  await screen.findByText(t.corrected);
});

test.each(LOCALES)("ticked results are not saved while their correction, or that of their report, is not (%s)", async (locale) => {
  await review([[200, DRAFT]], { locale });
  const report = t.codes.lab_reports.replace("{n}", "1");
  const save = () => press(t.save.replace("{n}", "1"));
  const links = () => within(screen.getByRole("alert")).getAllByRole("link").map((a) => [a.textContent, a.getAttribute("href")]);
  const typeIn = (name: string, label: string, value: string) => {
    openForm(name);
    fireEvent.change(form(name).getByLabelText(label), { target: { value } });
  };
  fireEvent.click(screen.getByRole("checkbox", { name: t.choose.replace("{name}", "Marker A") }));
  typeIn("Marker B", t.codes.value, "8");
  typeIn("Marker A", t.codes.value, "9");
  save();
  expect(screen.getByRole("alert")).toHaveTextContent(t.unsaved);
  expect(screen.getByRole("alert")).toHaveFocus();
  expect(links()).toEqual([["Marker A", "#correct-5"]]);
  expect(form("Marker A").getByLabelText(t.codes.value)).toHaveValue("9");
  fireEvent.click(form("Marker A").getByRole("button", { name: t.cancel }));
  typeIn(report, t.codes.laboratory, "Laboratory L");
  save();
  expect(links()).toEqual([[report, "#correct-4"]]);
  expect(document.getElementById("correct-4")).toContainElement(screen.getByRole("form", { name: titleOf(report) }));
  expect(sent).toEqual([]);
  fireEvent.click(form(report).getByRole("button", { name: t.cancel }));
  save(); // Marker B still holds typed text, but it is not ticked.
  await screen.findByText(t.saved);
  expect(sent).toEqual([["POST", "/api/drafts/7/confirm/", { version: 3, lines: [5] }]]);
});

const NOT_READ: [string, Reply, "refused" | "uncertain"][] = [
  ["version changed", [409, { code: "version_changed" }], "refused"],
  ["no answer", [0], "uncertain"],
];

test.each(NOT_READ)("%s: when the draft cannot be read again, the page does not say that it was", async (_name, reply, words) => {
  await review([reply], { reads: [[200, DRAFT], [0]] });
  openForm("Marker B");
  write(t.codes.value, "9");
  press(t.saveCorrection);
  expect(await screen.findByRole("alert")).toHaveTextContent(t[words]);
  expect(screen.getByLabelText(t.codes.value)).toHaveValue("9");
});

test.each(LOCALES)("a list that did not load is asked again, and an empty one says so (%s)", async (locale) => {
  await review([], { locale, lists: [[0], [200, []]] });
  openForm("Marker B");
  screen.getByText(t.markersLoading);
  expect(await screen.findByRole("alert")).toHaveTextContent(t.markersFailed);
  write(t.codes.value, "9");
  screen.getByRole("button", { name: t.markersAgain }).focus();
  press(t.markersAgain);
  expect(await screen.findByText(t.markersEmpty)).toHaveFocus();
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(screen.getByLabelText(t.codes.value)).toHaveValue("9");
});

test("loading the list again says each outcome and keeps the focus there", async () => {
  await review([], { lists: [[0], [0], [200, MARKERS]] });
  openForm("Marker B");
  const first = await screen.findByRole("alert");
  const retry = () => {
    screen.getByRole("button", { name: t.markersAgain }).focus();
    press(t.markersAgain);
    expect(screen.getByText(t.markersLoading)).toHaveFocus();
  };
  retry();
  const second = await screen.findByRole("alert");
  expect(second).not.toBe(first);
  expect(second).toHaveFocus();
  retry();
  expect(await screen.findByRole("combobox")).toHaveFocus();
});

test("a list that comes late does not take the focus from the field the person went to", async () => {
  await review([], { lists: [[0], [200, MARKERS]] });
  openForm("Marker B");
  await screen.findByRole("alert");
  press(t.markersAgain);
  screen.getByLabelText(t.codes.unit).focus();
  await screen.findByRole("combobox");
  expect(screen.getByLabelText(t.codes.unit)).toHaveFocus();
});

test("cancel sends nothing, forgets the text and gives the focus back", async () => {
  await review([]);
  openForm("Marker B");
  write(t.codes.value, "9");
  press(t.cancel);
  expect(screen.getByRole("button", { name: titleOf("Marker B") })).toHaveFocus();
  openForm("Marker B");
  expect(screen.getByLabelText(t.codes.value)).toHaveValue("2");
  expect(sent).toEqual([]);
});

test("the address can open the form of one line, never on an expired draft", async () => {
  window.history.pushState({}, "", "/drafts/review?id=7&correct=6");
  await review([]);
  form("Marker B");
  expect(screen.getAllByRole("form")).toHaveLength(1);
  cleanup();
  await review([], { reads: [[200, { ...DRAFT, state: "expired" }]] });
  expect(screen.queryByRole("form")).toBeNull();
  expect(screen.queryByRole("button", { name: /^Correct / })).toBeNull();
});

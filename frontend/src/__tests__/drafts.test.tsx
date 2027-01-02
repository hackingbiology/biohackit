// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { Draft } from "@/lib/drafts";
import { draftsStrings } from "@/lib/drafts-strings";
import { loadFixture } from "../../e2e/routes";

const push = jest.fn();
jest.doMock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const [LIST, ONE] = loadFixture("drafts.json").map((r) => r.body);
const DRAFT = ONE as Draft;
const t = draftsStrings.en;

type Reply = [status: number, body?: unknown];
let sent: unknown[];
let later: unknown[];

/** GET answers with `read`, or first with `later`; the others with `replies` in order. Status 0: offline. */
function server(read: unknown, replies: Reply[]) {
  sent = [];
  later = [];
  global.fetch = jest.fn(async (url: string, init: RequestInit) => {
    if (init.method === "GET") return { status: 200, json: async () => (later.length > 0 ? later.shift() : read) };
    sent.push([new URL(url).pathname, init.body && JSON.parse(String(init.body))]);
    const [status, body] = replies.shift() as Reply;
    if (status === 0) throw new TypeError("offline");
    return { status, json: async () => body };
  }) as unknown as typeof fetch;
}

async function paste(text: string, reply: Reply) {
  server(LIST, [reply]);
  const { default: Page } = await import("@/app/drafts/page");
  render(<Page />);
  await screen.findByRole("link", { name: /^Draft of/ });
  fireEvent.change(screen.getByLabelText(t.field), { target: { value: text } });
  press(t.check);
}

async function review(replies: Reply[], draft = DRAFT) {
  server(draft, replies);
  const { default: Page } = await import("@/app/drafts/review/page");
  render(<Page />);
  await screen.findByText(t.reviewIntro);
}

const press = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const tick = (name: string) => fireEvent.click(screen.getByRole("checkbox", { name }));
const save = () => press(/^Save the chosen/);
const tickTwo = () => {
  tick("Choose Marker A");
  tick("Choose Marker B");
  save();
};
const says = async (role: "alert" | "status", words: string | RegExp) => expect(await screen.findByRole(role)).toHaveTextContent(words);

function confirmed(ids: number[], hours: number): Draft {
  const [confirmed_at, undo_until] = [-hours, 24 - hours].map((h) => new Date(Date.now() + h * 3_600_000).toISOString());
  const confirmation = { id: 3, confirmed_at, undo_until };
  return { ...DRAFT, lines: DRAFT.lines.map((l) => (ids.includes(l.id) ? { ...l, confirmation } : l)) };
}

beforeEach(() => window.history.pushState({}, "", "/drafts/review?id=7"));

// scenario: agent-access::a-pasted-block-opens-the-page-to-check-it
test("the block is sent without the code marks around it, and its page opens", async () => {
  const block = '{\n  "format": "biohackit-draft/1", "missing": ["a ``` b"] \n}';
  await paste("\n```json\n" + block + "\n```\n", [201, DRAFT]);
  await waitFor(() => expect(push).toHaveBeenCalledWith("/drafts/review?id=7"));
  expect(sent).toEqual([["/api/drafts/", { block }]]);
});

// scenario: agent-access::a-refused-block-says-where-the-problem-is
test.each([
  [[400, { code: "not_text", path: "lab_reports[0].results[3].value" }], /Blood test report 1, Result 4, Value.*not_text lab_reports\[0/],
  [[409, { code: "too_many_drafts" }], t.tooMany],
  [[0], t.uncertain],
] as [Reply, string | RegExp][])("a refusal %j is explained and the text stays", async (reply, words) => {
  await paste("{ bad }", reply);
  await says("alert", words);
  expect(sent).toEqual([["/api/drafts/", { block: "{ bad }" }]]);
  expect(screen.getByLabelText(t.field)).toHaveValue("{ bad }");
});

// scenario: agent-access::the-page-confirms-only-the-lines-the-person-ticked
test("only the ticked lines are sent; with none, nothing is sent", async () => {
  await review([[201, { draft: confirmed([5, 6], 1) }]]);
  save();
  await says("alert", t.noneChosen);
  expect(sent).toEqual([]);
  tickTwo();
  await says("status", t.saved);
  expect(sent).toEqual([["/api/drafts/7/confirm/", { version: 3, lines: [5, 6] }]]);
  expect(screen.getByRole("link", { name: t.allReports })).toHaveAttribute("href", "/labs");
});

// scenario: agent-access::the-page-confirms-only-the-lines-the-person-ticked
test("a duplicate is accepted only by its name, and an old version is read again", async () => {
  const duplicates = [{ line: 6, validation_state: "retracted" }];
  await review([[409, { code: "already_in_record", duplicates }], [409, { code: "version_changed" }]]);
  tickTwo();
  await says("alert", t.duplicates);
  tick("Save Marker B again anyway");
  save();
  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(t.changed));
  const asked = { version: 3, lines: [5, 6] };
  expect(sent.map((s) => (s as unknown[])[1])).toEqual([asked, { ...asked, accept_duplicates: [6] }]);
  expect(screen.queryByRole("checkbox", { checked: true })).toBeNull();
});

// scenario: agent-access::the-page-confirms-only-the-lines-the-person-ticked
test("another value of the same day is named after the save, until the undo", async () => {
  const same_day = [{ line: 6, lab_report: 1, lab_result: 2, value: "9", unit: "unit-z", validation_state: "retracted" }];
  await review([[201, { draft: confirmed([5, 6], 1), same_day }], [200, { draft: DRAFT }]]);
  screen.getByText(/correct it here\. If you already saved that line, or a result of that report, undo the save first/);
  tickTwo();
  await says("status", t.saved);
  const words = /^Marker B: for the same day, your record also has 9 unit-z\. Its state there: \S+/;
  const notice = within(screen.getByRole("status"));
  expect(notice.getAllByRole("listitem")).toHaveLength(1);
  notice.getByText(words);
  expect(notice.getByRole("link", { name: t.allReports })).toHaveAttribute("href", "/labs");
  expect(screen.getAllByText(words)).toHaveLength(2);
  press(t.undo);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(t.undone));
  expect(screen.queryByText(words)).toBeNull();
});

test("a blocking code is beside its line", async () => {
  await review([[400, { code: "lines_blocked", lines: [{ line: 8, code: "value_not_plain" }] }]]);
  tick("Choose Marker C");
  save();
  await says("alert", t.blocked);
  expect(screen.getByRole("checkbox", { name: "Choose Marker C" })).toHaveAccessibleDescription(`Value: not given ${t.codes.value_not_plain}`);
});

// scenario: agent-access::the-page-confirms-only-the-lines-the-person-ticked
test("the same marker in two reports has two names, on the ticks and in the links", async () => {
  const [report, , result] = DRAFT.lines.slice(3);
  const values = { name: "marker b", value: "3", unit: "unit-c" };
  const lines = [...DRAFT.lines, { ...report, id: 9 }, { ...result, id: 10, parent: 9, values }];
  const duplicates = [6, 10].map((line) => ({ line, validation_state: null }));
  await review([[409, { code: "already_in_record", duplicates }]], { ...DRAFT, lines });
  const names = ["Marker B (Blood test report 1, Result 2)", "marker b (Blood test report 2, Result 1)"];
  names.forEach((name) => tick(`Choose ${name}`));
  save();
  await says("alert", t.duplicates);
  expect(within(screen.getByRole("alert")).getAllByRole("link").map((a) => a.textContent)).toEqual(names);
  names.forEach((name) => screen.getByRole("checkbox", { name: `Save ${name} again anyway` }));
  expect(screen.getByRole("checkbox", { name: `Choose ${names[1]}` })).toHaveAccessibleDescription(`Value: 3 Unit: unit-c ${t.twin}`);
});

// scenario: agent-access::the-page-confirms-only-the-lines-the-person-ticked
test("after a lost answer the draft is read again, and a second try claims only what is known", async () => {
  await review([[0], [409, { code: "version_changed" }]]);
  later = [DRAFT, confirmed([5, 6], 1)];
  tickTwo();
  await says("alert", t.uncertain);
  expect(screen.queryByRole("checkbox", { checked: true })).toBeNull();
  await waitFor(() => expect(screen.getByRole("button", { name: /^Save the chosen/ })).toBeEnabled());
  tickTwo();
  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(t.changed));
  expect(t.changed).not.toMatch(/nothing/i);
  expect(screen.getByRole("region", { name: t.savedTitle })).toHaveTextContent("Number of results: 2.");
  expect(screen.queryByRole("checkbox", { name: "Choose Marker B" })).toBeNull();
});

test.each([[[404], DRAFT, t.undoGone], [[0], DRAFT, t.uncertain], [[0], null, t.uncertain]] as [Reply, unknown, string][])(
  "an undo answered %j does not say that nothing changed", async (reply, next, words) => {
    await review([reply], confirmed([5], 1));
    later = [next];
    press(t.undo);
    await says("alert", words);
    expect(screen.queryByRole("button", { name: t.undo })).toBeNull();
  },
);

// scenario: agent-access::the-page-says-what-cannot-be-saved-yet
test("products and profile cannot be chosen, and text of the block is only text", async () => {
  await review([]);
  const products = screen.getByRole("region", { name: t.products });
  expect(products).toHaveTextContent(t.notYet);
  expect(products).toHaveTextContent("<b>Box A</b> Confirm all now");
  expect(within(products).queryByRole("checkbox")).toBeNull();
  expect(screen.getByRole("region", { name: t.codes.profile })).toHaveTextContent(t.notYet);
  expect(screen.getAllByRole("checkbox", { checked: false })).toHaveLength(3);
  screen.getByText(t.codes.value_unreadable);
  expect(sent).toEqual([]);
});

test("two unit warnings of a profile say which measure they are about", async () => {
  const warnings = ["height_unit", "weight_unit"].map((field) => ({ code: "unit_missing", field }));
  await review([], { ...DRAFT, lines: DRAFT.lines.map((l) => (l.kind === "profile" ? { ...l, warnings } : l)) });
  expect(screen.getByRole("region", { name: t.codes.profile })).toHaveTextContent(
    `${t.toLookAt}: Unit of height: ${t.codes.unit_missing} Unit of weight: ${t.codes.unit_missing}`,
  );
});

test("a save is undone, or the refusal is explained", async () => {
  await review([[409, { code: "changed_since" }], [200, { draft: DRAFT }]], confirmed([5], 1));
  press(t.undo);
  await says("alert", t.undoChanged);
  press(t.undo);
  await says("status", t.undone);
  expect(screen.getAllByRole("checkbox")).toHaveLength(3);
});

test("an expired draft has no tick and no late undo, and is discarded after a yes", async () => {
  await review([[204]], { ...confirmed([5], 25), state: "expired" });
  expect(screen.queryByRole("checkbox")).toBeNull();
  expect(screen.queryByRole("button", { name: t.undo })).toBeNull();
  const ask = jest.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
  press(t.discard);
  expect([ask.mock.calls, sent]).toEqual([[[t.discardAsk]], []]);
  press(t.discard);
  await says("status", t.discarded);
});

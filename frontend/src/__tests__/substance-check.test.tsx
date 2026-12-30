// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import CheckPage from "@/app/substances/check/page";
import { SubstanceCatalog } from "@/components/SubstanceCatalog";
import { checkStrings, substanceStrings } from "@/lib/i18n";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let sent: { method: string; path: string; body: unknown }[] = [];

const t = checkStrings.en;
const EXTRACTIONS = "/api/substances/extractions/";
const SUBSTANCES = "/api/substances/";

// Placeholder names only: none of them is real catalog data.
const substance = (id: number, name: string) => ({
  id,
  name,
  substance_class: "",
  class_source: "",
  class_fetched_on: null,
  codes: [],
  catalog_entries: [],
});
const item = (id: number, name: string, extra: Record<string, unknown> = {}) => ({
  id,
  submitted_name: name,
  language: "",
  status: "not_understood",
  substance: null,
  decision: "",
  decided_substance: null,
  ...extra,
});
const known = (id: number, name: string) => item(id, name, { status: "resolved", substance: 1 });
const extraction = (items: unknown[], extra: Record<string, unknown> = {}) => ({
  id: 7,
  committed_at: null,
  submitted: items.length,
  recognised: items.filter((i) => (i as { status: string }).status === "resolved").length,
  not_understood: items.filter((i) => (i as { status: string }).status !== "resolved").length,
  items,
  ...extra,
});

beforeEach(() => {
  sent = [];
  replies = {
    [`GET ${SUBSTANCES}`]: { status: 200, body: [substance(1, "Alpha"), substance(2, "Beta")] },
  };
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const r = replies[`${method} ${path}`] ?? { status: method === "GET" ? 404 : 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

/** WCAG 2.x A/AA axe rules on the rendered page (jsdom has no layout, so colour-contrast is left to the mobile gate). */
async function violations(): Promise<string[]> {
  const res = await axe.run(document.body, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    rules: { "color-contrast": { enabled: false } },
  });
  return res.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`);
}

const writes = () => sent.filter((s) => s.method !== "GET");

async function submitList(text: string, language = "") {
  const user = userEvent.setup();
  render(<CheckPage />);
  await user.type(await screen.findByLabelText(t.namesLabel), text);
  if (language) await user.type(screen.getByLabelText(t.languageLabel), language);
  return user;
}

// scenario: interventions-and-catalog::the-list-check-shows-submitted-recognised-and-not-understood
test("an empty list sends nothing, and the page shows the API's own counts and each name's status", async () => {
  const user = userEvent.setup();
  render(<CheckPage />);
  const names = await screen.findByLabelText(t.namesLabel);
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needNames);
  expect(names).toHaveFocus();
  expect(names).toHaveAttribute("aria-invalid", "true");
  expect(writes()).toHaveLength(0);

  // The counts are deliberately not the number of lines: the page shows what the API says.
  replies[`POST ${EXTRACTIONS}`] = {
    status: 201,
    body: { ...extraction([known(1, "alpha"), item(2, "Mystery one")]), submitted: 9, recognised: 4, not_understood: 5 },
  };
  await user.type(names, "alpha\n\n  Mystery one  \n");
  await user.type(screen.getByLabelText(t.languageLabel), "it");
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  const summary = await screen.findByText(`9 ${t.submitted}, 4 ${t.recognised}, 5 ${t.notUnderstood}`);
  expect(summary).toHaveAttribute("role", "status");
  expect(summary).toHaveFocus();
  expect(writes()).toEqual([
    {
      method: "POST",
      path: EXTRACTIONS,
      body: { entries: [{ name: "alpha", language: "it" }, { name: "Mystery one", language: "it" }] },
    },
  ]);
  expect(screen.getByText(`${t.recognisedAs} Alpha`)).toBeInTheDocument();
  expect(screen.getByText(t.notUnderstood)).toBeInTheDocument();
});

// scenario: interventions-and-catalog::the-list-check-shows-submitted-recognised-and-not-understood
test("no language is sent when the field is empty", async () => {
  replies[`POST ${EXTRACTIONS}`] = { status: 201, body: extraction([known(1, "alpha")]) };
  const user = await submitList("alpha");
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  await screen.findByText(`1 ${t.submitted}, 1 ${t.recognised}, 0 ${t.notUnderstood}`);
  expect(writes()[0].body).toEqual({ entries: [{ name: "alpha" }] });
});

// scenario: interventions-and-catalog::the-list-check-shows-submitted-recognised-and-not-understood
test("more than 50 names are refused before any request", async () => {
  const user = userEvent.setup();
  render(<CheckPage />);
  const names = await screen.findByLabelText(t.namesLabel);
  await user.click(names);
  await user.paste(Array.from({ length: 51 }, (_, i) => `n${i}`).join("\n"));
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.tooManyNames);
  expect(writes()).toHaveLength(0);
});

async function withUnknown(names = "Mystery one\nMystery two") {
  const body = extraction([item(1, "Mystery one"), item(2, "Mystery two")]);
  replies[`POST ${EXTRACTIONS}`] = { status: 201, body };
  const user = await submitList(names);
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  await screen.findByRole("heading", { name: t.itemsHeading });
  return user;
}

const save = () => screen.getByRole("button", { name: t.saveButton });

// scenario: interventions-and-catalog::a-not-understood-name-is-corrected-or-left-out
test("a name is corrected with nothing preselected, then left out after a confirm step, then the list is saved", async () => {
  const user = await withUnknown();
  expect(save()).toHaveAttribute("aria-disabled", "true");
  expect(screen.getByText(t.saveHint)).toBeInTheDocument();
  await user.click(save());
  expect(writes()).toHaveLength(1); // only the submit

  const select = screen.getByLabelText(`${t.chooseLabel} (Mystery one)`);
  expect(select).toHaveValue("");
  expect(within(select).getAllByRole("option").map((o) => o.textContent)).toEqual([t.chooseSubstance, "Alpha", "Beta"]);
  await user.click(screen.getByRole("button", { name: `${t.correctButton} (Mystery one)` }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needSubstance);
  expect(select).toHaveFocus();
  expect(writes()).toHaveLength(1);

  // The API gives the same decision to the same normalised name elsewhere (Q120): the page shows the re-read list.
  replies[`POST ${EXTRACTIONS}7/items/1/decide/`] = { status: 200, body: item(1, "Mystery one", { decision: "corrected", decided_substance: 2 }) };
  replies[`GET ${EXTRACTIONS}7/`] = {
    status: 200,
    body: extraction([
      item(1, "Mystery one", { decision: "corrected", decided_substance: 2 }),
      item(2, "Mystery two"),
    ]),
  };
  await user.selectOptions(select, "2");
  await user.click(screen.getByRole("button", { name: `${t.correctButton} (Mystery one)` }));
  expect((await screen.findByText(t.decided)).closest("[role=status]")).not.toBeNull();
  // Focus moves to the next name still to decide, not to the message after the list.
  expect(screen.getByLabelText(`${t.chooseLabel} (Mystery two)`)).toHaveFocus();
  expect(writes()[1]).toEqual({ method: "POST", path: `${EXTRACTIONS}7/items/1/decide/`, body: { decision: "corrected", substance: 2 } });
  expect(screen.getByText(`${t.correctedTo} Beta`)).toBeInTheDocument();
  expect(save()).toHaveAttribute("aria-disabled", "true");

  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery two)` }));
  expect(writes()).toHaveLength(2); // nothing sent before the confirm step
  expect(screen.getByRole("button", { name: new RegExp(t.confirmYes) })).toHaveFocus();
  await user.click(screen.getByRole("button", { name: t.cancel }));
  expect(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery two)` })).toHaveFocus();
  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery two)` }));

  replies[`POST ${EXTRACTIONS}7/items/2/decide/`] = { status: 200, body: item(2, "Mystery two", { decision: "left_out" }) };
  replies[`GET ${EXTRACTIONS}7/`] = {
    status: 200,
    body: extraction([
      item(1, "Mystery one", { decision: "corrected", decided_substance: 2 }),
      item(2, "Mystery two", { decision: "left_out" }),
    ]),
  };
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  await screen.findByText(t.leftOut);
  expect(save()).toHaveFocus(); // nothing is left to decide: focus goes to Save
  expect(await violations()).toEqual([]);
  expect(writes()[2]).toEqual({ method: "POST", path: `${EXTRACTIONS}7/items/2/decide/`, body: { decision: "left_out" } });
  expect(save()).not.toHaveAttribute("aria-disabled", "true");

  replies[`POST ${EXTRACTIONS}7/commit/`] = {
    status: 200,
    body: extraction(
      [
        item(1, "Mystery one", { decision: "corrected", decided_substance: 2 }),
        item(2, "Mystery two", { decision: "left_out" }),
      ],
      { committed_at: "2026-12-24T10:00:00Z" },
    ),
  };
  await user.click(save());
  expect(await screen.findByText(t.saved)).toHaveFocus();
  expect(writes()[3]).toEqual({ method: "POST", path: `${EXTRACTIONS}7/commit/`, body: null });
  // Read-only after commit: no decide control and no Save remain.
  expect(screen.queryByRole("button", { name: t.saveButton })).toBeNull();
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(screen.queryByRole("button", { name: new RegExp(t.leaveOutButton) })).toBeNull();
  expect(screen.getByRole("button", { name: t.checkAnother })).toBeInTheDocument();
  expect(await violations()).toEqual([]); // committed, read-only view
});

// scenario: interventions-and-catalog::a-not-understood-name-is-corrected-or-left-out
test("the same normalised name elsewhere in the list shows the decision from the re-read, with one decide request", async () => {
  const user = await withUnknown("Mystery one\nmystery one");
  const decided = { decision: "corrected", decided_substance: 1 };
  replies[`POST ${EXTRACTIONS}7/items/1/decide/`] = { status: 200, body: item(1, "Mystery one", decided) };
  replies[`GET ${EXTRACTIONS}7/`] = {
    status: 200,
    body: extraction([item(1, "Mystery one", decided), item(2, "mystery one", decided)]),
  };
  await user.selectOptions(screen.getAllByRole("combobox")[0], "1");
  await user.click(screen.getAllByRole("button", { name: new RegExp(t.correctButton) })[0]);
  await screen.findByText(t.decided);
  expect(screen.getAllByText(`${t.correctedTo} Alpha`)).toHaveLength(2);
  expect(writes().filter((w) => w.path.endsWith("/decide/"))).toHaveLength(1);
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(save()).toHaveFocus();
});

// scenario: interventions-and-catalog::a-not-understood-name-is-corrected-or-left-out
test("the check page is linked from /substances", async () => {
  render(<SubstanceCatalog />);
  expect(screen.getByRole("link", { name: substanceStrings.en.checkLink })).toHaveAttribute("href", "/substances/check");
});

// scenario: interventions-and-catalog::a-not-understood-name-is-corrected-or-left-out
test("a decision that was saved but whose re-read fails says the list could not be refreshed", async () => {
  const user = await withUnknown("Mystery one");
  replies[`POST ${EXTRACTIONS}7/items/1/decide/`] = { status: 200, body: item(1, "Mystery one", { decision: "left_out" }) };
  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery one)` }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  expect(await screen.findByText(t.refreshFailed)).toHaveFocus();
  // The confirmed decision is kept (name one has no controls left), and a re-read control exists.
  expect(screen.queryByLabelText(`${t.chooseLabel} (Mystery one)`)).toBeNull();
  expect(screen.getAllByRole("combobox")).toHaveLength(1);
  replies[`GET ${EXTRACTIONS}7/`] = { status: 200, body: extraction([item(1, "Mystery one", { decision: "left_out" })]) };
  await user.click(screen.getByRole("button", { name: t.readAgain }));
  await waitFor(() => expect(screen.queryByRole("button", { name: t.readAgain })).toBeNull());
  expect(screen.queryByRole("combobox")).toBeNull();
  // The re-read is announced and focus moves on (to Save: nothing is left to decide).
  expect(await screen.findByText(t.readAgainDone)).toBeInTheDocument();
  await waitFor(() => expect(save()).toHaveFocus());
});

// scenario: interventions-and-catalog::a-not-understood-name-is-corrected-or-left-out
test("while the list is stale every decide control is locked, even for a name with the same normalised text", async () => {
  replies[`POST ${EXTRACTIONS}`] = { status: 201, body: extraction([item(1, "Mystery one"), item(2, "mystery one")]) };
  const user = await submitList("Mystery one\nmystery one");
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  await screen.findByRole("heading", { name: t.itemsHeading });
  replies[`POST ${EXTRACTIONS}7/items/1/decide/`] = { status: 200, body: item(1, "Mystery one", { decision: "left_out" }) };
  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery one)` }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  await screen.findByText(t.refreshFailed);
  const writesBefore = writes().length;
  // Name two is still shown as undecided, but its controls must not act on an out-of-date list.
  const second = screen.getByRole("button", { name: `${t.leaveOutButton} (mystery one)` });
  await user.click(second);
  expect(screen.queryByRole("button", { name: new RegExp(t.confirmYes) })).toBeNull();
  expect(writes()).toHaveLength(writesBefore);
  expect(second).toHaveAttribute("aria-disabled", "true");
  await user.selectOptions(screen.getByLabelText(`${t.chooseLabel} (mystery one)`), "1");
  const correct = screen.getByRole("button", { name: `${t.correctButton} (mystery one)` });
  expect(correct).toHaveAttribute("aria-disabled", "true");
  await user.click(correct);
  expect(writes()).toHaveLength(writesBefore);
});

// scenario: interventions-and-catalog::a-not-understood-name-is-corrected-or-left-out
test("two decisions in a row each change the live region", async () => {
  const user = await withUnknown("Mystery one\nMystery two");
  const one = { decision: "left_out" };
  replies[`POST ${EXTRACTIONS}7/items/1/decide/`] = { status: 200, body: item(1, "Mystery one", one) };
  replies[`GET ${EXTRACTIONS}7/`] = { status: 200, body: extraction([item(1, "Mystery one", one), item(2, "Mystery two")]) };
  const region = () => screen.getAllByRole("status").find((e) => e.tabIndex === -1 && e.className.includes("text-sm"))!;
  const seen: (string | null)[] = [];
  const observer = new MutationObserver(() => seen.push(region().textContent));
  observer.observe(region(), { childList: true, characterData: true, subtree: true });
  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery one)` }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  await screen.findByText(t.decided);
  const two = { decision: "left_out" };
  replies[`POST ${EXTRACTIONS}7/items/2/decide/`] = { status: 200, body: item(2, "Mystery two", two) };
  replies[`GET ${EXTRACTIONS}7/`] = { status: 200, body: extraction([item(1, "Mystery one", one), item(2, "Mystery two", two)]) };
  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery two)` }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  await screen.findByText(t.decided);
  await new Promise((r) => setTimeout(r, 10));
  observer.disconnect();
  expect(seen.filter((x) => x === t.decided)).toHaveLength(2);
});

// scenario: interventions-and-catalog::the-list-check-refuses-and-fails-in-plain-language
test("a refused save shows the API's sentence, and the list stays open", async () => {
  const user = await withUnknown("Mystery one");
  replies[`POST ${EXTRACTIONS}7/items/1/decide/`] = { status: 200, body: item(1, "Mystery one", { decision: "left_out" }) };
  replies[`GET ${EXTRACTIONS}7/`] = { status: 200, body: extraction([item(1, "Mystery one", { decision: "left_out" })]) };
  await user.click(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery one)` }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  await screen.findByText(t.decided);
  replies[`POST ${EXTRACTIONS}7/commit/`] = { status: 400, body: { detail: "Decide the 1 name(s) not understood before saving." } };
  await user.click(save());
  const notice = await screen.findByText(`Decide the 1 name(s) not understood before saving. ${t.nothingChanged}`);
  expect(notice).toHaveAttribute("role", "status");
  expect(notice).toHaveFocus();
  expect(save()).toBeInTheDocument();
});

// scenario: interventions-and-catalog::the-list-check-refuses-and-fails-in-plain-language
test.each([
  [400, { entries: "Send at most 50 names at once." }, `Send at most 50 names at once. ${t.nothingChanged}`],
  [404, { detail: "Not found." }, `${t.notFound} ${t.nothingChanged}`],
  [429, { detail: "Request was throttled." }, `${t.tooMany} ${t.nothingChanged}`],
  [500, {}, `${t.failed} ${t.nothingChanged}`],
])("a %i answer to the check is announced once in plain words", async (status, body, words) => {
  replies[`POST ${EXTRACTIONS}`] = { status, body };
  const user = await submitList("alpha");
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  const notice = await screen.findByText(words);
  expect(notice).toHaveAttribute("role", "status");
  expect(notice).toHaveFocus();
  expect(screen.getByLabelText(t.namesLabel)).toHaveValue("alpha");
});

// scenario: interventions-and-catalog::the-list-check-refuses-and-fails-in-plain-language
test("a 401 links to sign-in", async () => {
  replies[`POST ${EXTRACTIONS}`] = { status: 401, body: {} };
  const user = await submitList("alpha");
  await user.click(screen.getByRole("button", { name: t.checkButton }));
  expect(await screen.findByText(`${t.signIn} ${t.nothingChanged}`)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
});

// scenario: interventions-and-catalog::the-list-check-refuses-and-fails-in-plain-language
test("without the catalog a name cannot be corrected, says so, and can still be left out", async () => {
  replies[`GET ${SUBSTANCES}`] = { status: 500, body: {} };
  await withUnknown("Mystery one");
  expect(screen.getByText(t.catalogFailed)).toBeInTheDocument();
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(screen.getByRole("button", { name: `${t.leaveOutButton} (Mystery one)` })).toBeInTheDocument();
});

// scenario: interventions-and-catalog::the-list-check-refuses-and-fails-in-plain-language
test("every control has a label, the page has one h1, and the language is declared", async () => {
  await withUnknown("Mystery one");
  expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
  expect(screen.getByRole("main")).toHaveAttribute("lang", "en");
  expect(await violations()).toEqual([]); // result view with decide controls
  await userEvent.setup().click(screen.getByRole("button", { name: `${t.correctButton} (Mystery one)` }));
  await screen.findByRole("alert");
  expect(await violations()).toEqual([]); // with the alert shown
  for (const control of screen.getAllByRole("combobox")) expect(control).toHaveAccessibleName();
  for (const button of screen.getAllByRole("button")) expect(button).toHaveAccessibleName();
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SubstanceCatalog } from "@/components/SubstanceCatalog";
import { substanceStrings } from "@/lib/i18n";
import type { Substance } from "@/lib/substances";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let sent: { method: string; path: string; body: unknown }[] = [];

beforeEach(() => {
  replies = {};
  sent = [];
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const r = replies[`${method} ${path}`] ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const t = substanceStrings.en;
const LIST = "GET /api/substances/";
const RESOLVE = "POST /api/substances/resolve/";

// Placeholder values: none of these names, codes or sources is real.
const substance = (id: number, name: string, extra: Partial<Substance> = {}): Substance => ({
  id,
  name,
  substance_class: "",
  class_source: "",
  class_fetched_on: null,
  codes: [
    {
      id: id * 10,
      system: "placeholder-system",
      code: `CODE-${id}`,
      source: `Source ${id}`,
      fetched_on: "2026-01-02",
      provisional: false,
    },
  ],
  catalog_entries: [],
  ...extra,
});

const lookups = () => sent.filter((s) => s.method === "POST");

// scenario: interventions-and-catalog::the-catalog-list-shows-each-code-with-its-source-and-fetch-date
test("the list shows each code as stored with source and fetch date, marks a provisional one, and filters by name", async () => {
  const user = userEvent.setup();
  const provisional = substance(2, "Beta Placeholder");
  provisional.codes[0].provisional = true;
  replies[LIST] = {
    status: 200,
    body: [
      substance(1, "Alpha Placeholder", { substance_class: "class-x", class_source: "Class source", class_fetched_on: "2026-02-03" }),
      provisional,
    ],
  };
  render(<SubstanceCatalog />);
  const alpha = await screen.findByRole("heading", { name: "Alpha Placeholder" });
  const card = alpha.parentElement as HTMLElement;
  expect(within(card).getByText("Code: CODE-1")).toBeInTheDocument();
  expect(within(card).getByText("Source: Source 1")).toBeInTheDocument();
  expect(within(card).getByText("Fetched on: 2026-01-02")).toBeInTheDocument();
  expect(within(card).getByText(/class-x \(source Class source, fetched on 2026-02-03\)/)).toBeInTheDocument();
  expect(within(card).queryByText(t.provisional)).toBeNull();
  const beta = screen.getByRole("heading", { name: "Beta Placeholder" }).parentElement as HTMLElement;
  expect(within(beta).getByText(t.provisional)).toBeInTheDocument();

  await user.type(screen.getByLabelText(t.filterLabel), "BETA");
  expect(screen.queryByRole("heading", { name: "Alpha Placeholder" })).toBeNull();
  expect(screen.getByRole("heading", { name: "Beta Placeholder" })).toBeInTheDocument();
  await user.clear(screen.getByLabelText(t.filterLabel));
  await user.type(screen.getByLabelText(t.filterLabel), "zzz");
  expect(screen.getByText(t.noMatch)).toHaveAttribute("role", "status");
  await user.clear(screen.getByLabelText(t.filterLabel));
  expect(screen.getByText(`${t.count} 2`)).toHaveAttribute("role", "status");
});

// scenario: evidence-catalog::from-a-category-to-an-entry-and-back
test("a substance links to each of its catalog entries, and one without an entry shows no link", async () => {
  replies[LIST] = {
    status: 200,
    body: [
      substance(1, "Alpha Placeholder", {
        catalog_entries: [
          { slug: "alpha one", name: "Alpha review", state: "live" },
          { slug: "alpha-two", name: "Old alpha review", state: "withdrawn" },
        ],
      }),
      substance(2, "Beta Placeholder"),
    ],
  };
  render(<SubstanceCatalog />);
  const alpha = (await screen.findByRole("heading", { name: "Alpha Placeholder" })).parentElement as HTMLElement;
  expect(within(alpha).getByText(t.entriesLabel)).toBeInTheDocument();
  expect(within(alpha).getByRole("link", { name: "Alpha review" })).toHaveAttribute("href", "/catalog/alpha%20one");
  const old = within(alpha).getByRole("link", { name: "Old alpha review" });
  expect(old).toHaveAttribute("href", "/catalog/alpha-two");
  expect(old.parentElement).toHaveTextContent(t.entryWithdrawn);
  const beta = screen.getByRole("heading", { name: "Beta Placeholder" }).parentElement as HTMLElement;
  expect(within(beta).queryByRole("link")).toBeNull();
  expect(within(beta).queryByText(t.entriesLabel)).toBeNull();
});

// scenario: interventions-and-catalog::a-name-lookup-shows-the-resolved-substance-or-says-it-was-queued
test("a resolved name shows the substance as the API gave it", async () => {
  const user = userEvent.setup();
  replies[LIST] = { status: 200, body: [] };
  const found = substance(7, "Gamma Placeholder");
  replies[RESOLVE] = {
    status: 200,
    body: { status: "resolved", reason: "", substance: found, codes: found.codes, review_item_id: null, candidates: [] },
  };
  render(<SubstanceCatalog />);
  await screen.findByText(t.empty);
  await user.type(screen.getByLabelText(t.lookupLabel), "  gamma  ");
  await user.click(screen.getByRole("button", { name: t.lookupButton }));
  expect(await screen.findByRole("heading", { name: "Gamma Placeholder" })).toBeInTheDocument();
  expect(screen.getByText(t.resolvedLine)).toHaveAttribute("role", "status");
  expect(lookups()[0].body).toEqual({ name: "gamma" });
});

// scenario: interventions-and-catalog::a-name-lookup-shows-the-resolved-substance-or-says-it-was-queued
test("an ambiguous name is reported as queued and no candidate is shown as resolved", async () => {
  const user = userEvent.setup();
  replies[LIST] = { status: 200, body: [] };
  replies[RESOLVE] = {
    status: 200,
    body: {
      status: "ambiguous",
      reason: "near_match",
      substance: null,
      codes: [],
      review_item_id: 12,
      candidates: [{ id: 3, name: "Near Placeholder" }],
    },
  };
  render(<SubstanceCatalog />);
  await user.type(screen.getByLabelText(t.lookupLabel), "nearly");
  await user.click(screen.getByRole("button", { name: t.lookupButton }));
  expect(await screen.findByText(t.notUnderstood)).toHaveAttribute("role", "status");
  expect(screen.getByText(`${t.reviewItem} 12`)).toBeInTheDocument();
  expect(screen.queryByText(/Near Placeholder/)).toBeNull();
  expect(screen.queryByText(t.resolvedLine)).toBeNull();
});

// scenario: interventions-and-catalog::the-lookup-and-the-list-refuse-and-fail-in-plain-language
test("an empty name sends nothing and links the message to the field; 400, 429, 401 and failures are plain", async () => {
  const user = userEvent.setup();
  replies[LIST] = { status: 200, body: [] };
  render(<SubstanceCatalog />);
  const field = screen.getByLabelText(t.lookupLabel);
  const go = screen.getByRole("button", { name: t.lookupButton });
  await user.click(go);
  expect(lookups()).toEqual([]);
  expect(screen.getByText(t.needName)).toHaveAttribute("role", "status");
  expect(field).toHaveFocus();
  expect(field).toHaveAttribute("aria-invalid", "true");
  expect(field).toHaveAttribute("aria-describedby", "lookup-message");

  await user.type(field, "x");
  for (const [status, body, text] of [
    [400, { name: ["Enter text."] }, "name: Enter text."],
    [429, {}, t.tooMany],
    [401, {}, t.signedOut],
    [403, {}, t.signedOut],
    [500, {}, t.failed],
  ] as const) {
    replies[RESOLVE] = { status, body };
    await user.click(go);
    const message = await screen.findByText(text);
    expect(message).toHaveAttribute("role", "status");
    expect(message).toHaveFocus();
    expect(field).toHaveAttribute("aria-invalid", "false");
    const link = screen.queryByRole("link", { name: t.signInLink });
    if (text === t.signedOut) expect(link).toHaveAttribute("href", "/sign-in");
    else expect(link).toBeNull();
  }
  (global.fetch as jest.Mock<typeof fetch>).mockRejectedValueOnce(new Error("offline"));
  await user.click(go);
  expect(await screen.findByText(t.failed)).toBeInTheDocument();
  expect(document.querySelectorAll("[role=alert], [aria-live]").length).toBe(1);
});

// scenario: interventions-and-catalog::the-lookup-and-the-list-refuse-and-fail-in-plain-language
test("the list says so when the catalog is empty, signed out or cannot be read", async () => {
  replies[LIST] = { status: 200, body: [] };
  const first = render(<SubstanceCatalog />);
  expect(await screen.findByText(t.empty)).toBeInTheDocument();
  first.unmount();

  replies[LIST] = { status: 401, body: {} };
  const second = render(<SubstanceCatalog />);
  expect(await screen.findByText(t.signIn, { exact: false })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
  second.unmount();

  replies[LIST] = { status: 500, body: {} };
  render(<SubstanceCatalog />);
  expect(await screen.findByText(t.genericError)).toBeInTheDocument();
});

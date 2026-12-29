// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { PublicProtocolList } from "@/components/PublicProtocolList";
import { PublicProtocolDetail } from "@/components/PublicProtocolDetail";
import { PublicProtocolFork } from "@/components/PublicProtocolFork";
import { libraryStrings } from "@/lib/i18n";

interface Reply {
  status: number;
  body: unknown;
}

interface Call {
  method: string;
  path: string;
  credentials: RequestCredentials | undefined;
}

const SESSION = "/_allauth/browser/v1/auth/session";
const l = libraryStrings.en;
let replies: Record<string, Reply> = {};
let calls: Call[] = [];
let failAll = false;

const signedIn = { status: 200, body: { meta: { is_authenticated: true } } };
const signedOut = { status: 401, body: { meta: { is_authenticated: false } } };

beforeEach(() => {
  replies = { [SESSION]: signedIn };
  calls = [];
  failAll = false;
  window.history.replaceState(null, "", "/library");
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const u = new URL(String(url));
    calls.push({ method: init?.method ?? "GET", path: u.pathname, credentials: init?.credentials });
    if (failAll && u.pathname !== SESSION) throw new TypeError("network down");
    const r = replies[u.pathname] ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

// Placeholder values: none of these titles, names, doses, units or codes is real.
const published = (id: number, extra: Record<string, unknown> = {}) => ({
  id,
  title: `Library protocol ${id}`,
  origin: "community",
  level: "research",
  state: "active",
  published_version: 3,
  cycles: [{ label: "cycle A", on_days: 5, off_days: 2 }],
  goals: ["goal text A"],
  forked_from: null,
  interventions: [
    {
      name: "Substance A",
      amount: "0.50",
      unit: "xa",
      schedule: "schedule text as entered",
      basis: "absolute",
      provenance: "human-derived",
      provenance_source: "source S",
      route: "oral",
      formulation: "",
    },
  ],
  measures: [{ loinc_code: "0000-0", purpose: "safety" }],
  ...extra,
});

const openDetail = (id: string) => {
  window.history.replaceState(null, "", `/library/protocol?id=${id}`);
  return render(<PublicProtocolDetail />);
};

async function axeViolations(container: HTMLElement): Promise<string[]> {
  // jsdom computes no layout, so colour contrast is left to the mobile gate (which runs axe in a browser).
  const result = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  return result.violations.map((v) => `${v.id}: ${v.help}`);
}

// scenario: protocols::the-library-lists-published-protocols-with-origin-and-level
// scenario: protocols::research-level-protocol-is-labelled
test("the library lists each published protocol with origin, a distinct level label and its version", async () => {
  replies["/api/public/protocols/"] = {
    status: 200,
    body: [published(7), published(8, { origin: "curated", level: "medical" }), published(9, { level: "" })],
  };
  const { container } = render(<PublicProtocolList />);
  const link = await screen.findByRole("link", { name: "Library protocol 7" });
  expect(link).toHaveAttribute("href", "/library/protocol?id=7");
  const items = screen.getAllByRole("listitem").filter((li) => li.querySelector("a[href^='/library/protocol']"));
  expect(items).toHaveLength(3);
  expect(within(items[0]).getByText("Research level (experimental)")).toBeInTheDocument();
  expect(within(items[0]).getByText("Origin: community")).toBeInTheDocument();
  expect(within(items[0]).getByText("Published version: 3")).toBeInTheDocument();
  expect(within(items[1]).getByText("Medical level")).toBeInTheDocument();
  expect(within(items[1]).getByText("Origin: curated")).toBeInTheDocument();
  expect(within(items[1]).queryByText(/experimental/)).toBeNull();
  expect(within(items[2]).getByText("Level not chosen")).toBeInTheDocument();
  // Research and medical differ in words and in style, not in colour alone.
  const research = within(items[0]).getByText(l.levelResearch);
  const medical = within(items[1]).getByText(l.levelMedical);
  expect(research.className).not.toEqual(medical.className);
  expect(calls).toEqual([{ method: "GET", path: "/api/public/protocols/", credentials: "omit" }]);
  expect(await axeViolations(container)).toEqual([]);
});

// scenario: protocols::the-library-detail-shows-only-public-items-and-lineage
// scenario: protocols::research-level-protocol-is-labelled
test("the detail shows the public items as returned and links the protocol it was copied from", async () => {
  replies["/api/public/protocols/7/"] = { status: 200, body: published(7, { forked_from: { protocol: 4, version: 2 } }) };
  const { container } = openDetail("7");
  expect(await screen.findByRole("heading", { level: 1, name: "Library protocol 7" })).toBeInTheDocument();
  expect(screen.getByText("Research level (experimental)")).toBeInTheDocument();
  expect(screen.getByText("Published version: 3")).toBeInTheDocument();
  expect(screen.getByText("goal text A")).toBeInTheDocument();
  expect(screen.getByText("cycle A: 5 days on, 2 days off")).toBeInTheDocument();
  const row = screen.getByRole("row", { name: /Substance A/ });
  for (const cell of ["0.50", "xa", "schedule text as entered", "oral", "absolute", "human-derived (source S)"]) {
    expect(within(row).getByText(cell)).toBeInTheDocument();
  }
  const measure = screen.getByRole("row", { name: /0000-0/ });
  expect(within(measure).getByText("safety")).toBeInTheDocument();
  const lineage = screen.getByRole("link", { name: "Copied from library protocol 4, version 2" });
  expect(lineage).toHaveAttribute("href", "/library/protocol?id=4");
  // Only the public view is read; no owner endpoint, and no cookie on the public call.
  const reads = calls.filter((c) => c.path !== SESSION);
  expect(reads).toEqual([{ method: "GET", path: "/api/public/protocols/7/", credentials: "omit" }]);
  expect(await axeViolations(container)).toEqual([]);
});

test("a protocol copied from nothing in the library says so", async () => {
  replies["/api/public/protocols/7/"] = { status: 200, body: published(7, { level: "medical" }) };
  openDetail("7");
  expect(await screen.findByText(l.notForked)).toBeInTheDocument();
  expect(screen.getByText("Medical level")).toBeInTheDocument();
});

// scenario: protocols::a-signed-in-user-forks-from-the-library
test("a signed-in user copies the protocol and the new draft opens", async () => {
  const user = userEvent.setup();
  const open = jest.fn();
  replies["/api/protocols/7/fork/"] = { status: 201, body: { id: 42 } };
  render(<PublicProtocolFork id="7" l={l} open={open} />);
  await user.click(await screen.findByRole("button", { name: l.forkButton }));
  expect(calls.find((c) => c.method === "POST")).toEqual({
    method: "POST",
    path: "/api/protocols/7/fork/",
    credentials: "include",
  });
  expect(open).toHaveBeenCalledWith("/protocols/42");
  expect(screen.getByRole("status")).toHaveTextContent(l.forkDone);
});

// scenario: protocols::a-signed-in-user-forks-from-the-library
test.each([
  [401, l.forkSessionEnded],
  [403, l.forkSessionEnded],
  [404, l.forkNotFound],
  [429, l.forkThrottled],
  [500, l.forkFailed],
])("a %i answer to the copy is a plain sentence and opens nothing", async (status, text) => {
  const user = userEvent.setup();
  const open = jest.fn();
  replies["/api/protocols/7/fork/"] = { status, body: {} };
  render(<PublicProtocolFork id="7" l={l} open={open} />);
  await user.click(await screen.findByRole("button", { name: l.forkButton }));
  expect(await screen.findByRole("alert")).toHaveTextContent(text);
  expect(open).not.toHaveBeenCalled();
});

// scenario: protocols::an-anonymous-visitor-is-asked-to-sign-in-to-fork
test("a signed-out visitor gets a sign-in link back to the page and no copy button", async () => {
  replies[SESSION] = signedOut;
  replies["/api/public/protocols/7/"] = { status: 200, body: published(7) };
  openDetail("7");
  const link = await screen.findByRole("link", { name: l.forkSignInLink });
  expect(link).toHaveAttribute("href", `/sign-in?next=${encodeURIComponent("/library/protocol?id=7")}`);
  expect(screen.getByText(l.forkSignIn)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: l.forkButton })).toBeNull();
  expect(calls.some((c) => c.method === "POST")).toBe(false);
});

// scenario: protocols::library-empty-missing-and-failing-states-are-plain-language
test("an empty library says that nothing is published yet", async () => {
  replies["/api/public/protocols/"] = { status: 200, body: [] };
  render(<PublicProtocolList />);
  expect(await screen.findByText(l.empty)).toHaveAttribute("role", "status");
});

// scenario: protocols::library-empty-missing-and-failing-states-are-plain-language
test.each([
  ["list", 429, l.throttled],
  ["list", 500, l.genericError],
  ["detail", 404, l.notFound],
  ["detail", 429, l.throttled],
  ["detail", 500, l.genericError],
])("the %s page states a %i answer in plain words with a way back", async (page, status, text) => {
  replies["/api/public/protocols/"] = { status, body: {} };
  replies["/api/public/protocols/7/"] = { status, body: {} };
  if (page === "list") render(<PublicProtocolList />);
  else openDetail("7");
  expect(await screen.findByRole("alert")).toHaveTextContent(text);
  expect(screen.getByRole("link", { name: l.backToLibrary })).toHaveAttribute("href", "/library");
});

// scenario: protocols::library-empty-missing-and-failing-states-are-plain-language
test("a failed call and a missing id are stated in plain words", async () => {
  failAll = true;
  const { unmount } = render(<PublicProtocolList />);
  expect(await screen.findByRole("alert")).toHaveTextContent(l.genericError);
  unmount();
  window.history.replaceState(null, "", "/library/protocol");
  render(<PublicProtocolDetail />);
  expect(await screen.findByRole("alert")).toHaveTextContent(l.missingId);
  // Without an id no detail request is sent.
  expect(calls.map((c) => c.path).filter((p) => /^\/api\/public\/protocols\/.+/.test(p))).toEqual([]);
});

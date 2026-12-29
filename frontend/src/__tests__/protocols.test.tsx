// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, within } from "@testing-library/react";
import { ProtocolList } from "@/components/ProtocolList";
import { ProtocolDetail } from "@/components/ProtocolDetail";
import { ProtocolDiff } from "@/components/ProtocolDiff";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let calls: string[] = [];

beforeEach(() => {
  replies = {};
  calls = [];
  global.fetch = jest.fn(async (url: unknown) => {
    const u = new URL(String(url));
    calls.push(u.pathname + u.search);
    const r = replies[u.pathname] ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

// Placeholder values: none of these names, doses or units is real.
const protocol = (id: number, extra: Record<string, unknown> = {}) => ({
  id,
  title: `Protocol ${id}`,
  state: "active",
  origin: "community",
  level: "",
  in_effect_since: null,
  tracked_since: "2026-01-02",
  history: "synthesized",
  lineage_note: "rebuilt from a note",
  interventions: [
    {
      name: "Substance A",
      amount: "0.50",
      unit: "xa",
      schedule: "twice a day, text as entered",
      basis: "per_body_weight",
      provenance: "animal-derived",
      provenance_source: "source S",
      route: "oral",
      formulation: "",
    },
  ],
  cycles: [{ label: "cycle A", on_days: 5, off_days: 2 }],
  measures: [],
  goals: [],
  latest_version: 2,
  ...extra,
});

const version = (number: number, reason: string) => ({
  number,
  origin: "community",
  level: "research",
  created_at: `2026-01-0${number}T03:04:05Z`,
  reason,
});

// scenario: protocols::the-list-shows-the-user-s-protocols
test("the list shows each protocol with state, origin, level and a link", async () => {
  replies["/api/protocols/"] = {
    status: 200,
    body: [protocol(7), protocol(8, { level: "medical", origin: "curated" })],
  };
  render(<ProtocolList />);
  const link = await screen.findByRole("link", { name: "Protocol 7" });
  expect(link).toHaveAttribute("href", "/protocols/7");
  expect(screen.getByRole("link", { name: "Protocol 8" })).toHaveAttribute("href", "/protocols/8");
  const items = screen.getAllByRole("listitem");
  expect(items.some((li) => /Level: medical/.test(li.textContent ?? ""))).toBe(true);
  expect(items.some((li) => /Origin: curated/.test(li.textContent ?? ""))).toBe(true);
  expect(screen.getAllByText(/Level: not chosen/)).toHaveLength(1);
});

// scenario: protocols::the-detail-shows-the-current-version
test("the detail shows each intervention exactly as the API returned it", async () => {
  window.history.pushState({}, "", "/protocols/7");
  replies["/api/protocols/7/"] = { status: 200, body: protocol(7) };
  replies["/api/protocols/7/versions/"] = { status: 200, body: [] };
  render(<ProtocolDetail />);
  const table = await screen.findByRole("table");
  const row = within(table).getByRole("row", { name: /Substance A/ });
  const cells = within(row).getAllByRole("cell").map((c) => c.textContent);
  expect(cells).toEqual([
    "0.50",
    "xa",
    "twice a day, text as entered",
    "oral",
    "per body weight",
    "animal-derived (source S)",
    "not given",
  ]);
  expect(screen.getByText(/Origin: community/)).toBeInTheDocument();
  expect(screen.getByText(/Level: not chosen/)).toBeInTheDocument();
  expect(screen.getByText("Latest version: 2")).toBeInTheDocument();
});

// scenario: protocols::the-detail-lists-the-version-history
test("the detail lists versions and links the comparison of 1 with 2", async () => {
  window.history.pushState({}, "", "/protocols/7");
  replies["/api/protocols/7/"] = { status: 200, body: protocol(7) };
  replies["/api/protocols/7/versions/"] = {
    status: 200,
    body: [version(1, "first"), version(2, "corrected a dose")],
  };
  render(<ProtocolDetail />);
  const link = await screen.findByRole("link", { name: "Compare version 1 with version 2" });
  expect(link).toHaveAttribute("href", "/protocols/7/diff?from=1&to=2");
  expect(screen.getByText("corrected a dose")).toBeInTheDocument();
  expect(screen.getByText("first")).toBeInTheDocument();
  expect(screen.getAllByText("research").length).toBeGreaterThanOrEqual(2);
});

// scenario: protocols::the-comparison-shows-two-versions
test("the comparison shows changed facets, unchanged facets and field changes", async () => {
  window.history.pushState({}, "", "/protocols/7/diff?from=1&to=2");
  const facet = (changed: boolean, unified: string[]) => ({ changed, unified });
  replies["/api/protocols/7/diff/"] = {
    status: 200,
    body: {
      from: 1,
      to: 2,
      facets: {
        interventions: facet(false, []),
        doses: facet(true, ["-amount 1", "+amount 2"]),
        cycles: facet(false, []),
        measures: facet(false, []),
      },
      changes: [{ field: "level", old: "", new: "research" }],
    },
  };
  render(<ProtocolDiff />);
  expect(
    await screen.findByRole("heading", { level: 1, name: "Compare version 1 with version 2" }),
  ).toBeInTheDocument();
  expect(calls).toContain("/api/protocols/7/diff/?from=1&to=2");
  expect(screen.getByTestId("unified-doses").textContent).toBe("-amount 1\n+amount 2");
  expect(screen.getAllByText("unchanged")).toHaveLength(3);
  expect(screen.getByText("level: empty → research")).toBeInTheDocument();
});

// scenario: protocols::empty-missing-and-failing-states-are-stated-in-plain-language
test("each problem state has its own plain message", async () => {
  replies["/api/protocols/"] = { status: 200, body: [] };
  const empty = render(<ProtocolList />);
  expect(await screen.findByText("You have no protocols yet.")).toBeInTheDocument();
  empty.unmount();

  window.history.pushState({}, "", "/protocols/7");
  replies["/api/protocols/7/"] = { status: 404, body: { detail: "Not found." } };
  replies["/api/protocols/7/versions/"] = { status: 404, body: {} };
  const missing = render(<ProtocolDetail />);
  expect(await screen.findByRole("heading", { name: /was not found/ })).toBeInTheDocument();
  missing.unmount();

  window.history.pushState({}, "", "/protocols/7/diff?from=1&to=x");
  replies["/api/protocols/7/diff/"] = { status: 400, body: { to: "Not a version number." } };
  const refused = render(<ProtocolDiff />);
  expect(await screen.findByText(/cannot be compared/)).toBeInTheDocument();
  expect(screen.getByText(/Not a version number\./)).toBeInTheDocument();
  refused.unmount();

  window.history.pushState({}, "", "/protocols/7/diff?from=1&to=99");
  replies["/api/protocols/7/diff/"] = { status: 404, body: { detail: "Not found." } };
  const noVersion = render(<ProtocolDiff />);
  expect(await screen.findByRole("heading", { name: /comparison was not found/ })).toBeInTheDocument();
  expect(screen.queryByText(/This protocol was not found/)).toBeNull();
  noVersion.unmount();

  replies["/api/protocols/"] = { status: 401, body: {} };
  const signedOut = render(<ProtocolList />);
  expect(await screen.findByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/sign-in");
  signedOut.unmount();

  replies["/api/protocols/"] = { status: 500, body: {} };
  render(<ProtocolList />);
  expect(await screen.findByText(/Something went wrong/)).toBeInTheDocument();
});

// scenario: protocols::the-detail-shows-the-current-version
test("the detail shows history flag, lineage note, cycles, language and title", async () => {
  window.history.pushState({}, "", "/protocols/7");
  replies["/api/protocols/7/"] = { status: 200, body: protocol(7) };
  replies["/api/protocols/7/versions/"] = { status: 200, body: [] };
  render(<ProtocolDetail />);
  await screen.findByRole("table");
  expect(screen.getByText(/History: rebuilt afterwards/)).toBeInTheDocument();
  expect(screen.getByText(/Note on origin: rebuilt from a note/)).toBeInTheDocument();
  expect(screen.getByText("cycle A: 5 days on, 2 days off")).toBeInTheDocument();
  expect(screen.getByRole("main")).toHaveAttribute("lang", "en");
  expect(document.title).toBe("Protocol — biohack.it");
});

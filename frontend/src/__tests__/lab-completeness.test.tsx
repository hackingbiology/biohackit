// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { LabCompleteness, relativeAge } from "@/components/LabCompleteness";
import { labStrings } from "@/lib/i18n";

const t = labStrings.en;

// Placeholder values only: the group name, codes and source are not real.
const source = { name: "Source X", version: "1", url: "https://example.org/x" };
const marker = (id: number, code: string) => ({ biomarker_id: id, loinc_code: code });
const sparse = {
  name: "Metabolic",
  source,
  expected_count: 13,
  present_count: 6,
  present: [0, 1, 2, 3, 4, 5].map((n) => marker(n, `0000-${n}`)),
  missing: [6, 7, 8, 9, 10, 11, 12].map((n) => marker(n, `1111-${n}`)),
  last_collected_at: "2026-01-02T03:04:05Z",
  age_days: 125,
  sparse: true,
};

type Reply = { status: number; body: unknown };
let reply: Reply;
let calls: number;

beforeEach(() => {
  calls = 0;
  reply = { status: 200, body: { panels: [sparse] } };
  global.fetch = jest.fn(async () => {
    calls += 1;
    return { status: reply.status, json: async () => reply.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

test("a sparse panel reads 'Metabolic: 6/13, last updated 4 months ago' with the sparse note", async () => {
  // scenario: biomarkers-and-labs::sparse-metabolic-panel
  render(<LabCompleteness />);
  expect(
    await screen.findByRole("heading", { name: "Metabolic: 6/13, last updated 4 months ago" }),
  ).toBeInTheDocument();
  expect(screen.getByText(t.complSparse)).toBeInTheDocument();
  expect(screen.getByText("0000-3")).toBeInTheDocument();
  expect(screen.getByText("1111-12")).toBeInTheDocument();
  expect(screen.getByText(/Source X 1 — https:\/\/example.org\/x/)).toBeInTheDocument();
});

test("a complete panel has no sparse note and 'none' under missing", async () => {
  reply = {
    status: 200,
    body: { panels: [{ ...sparse, expected_count: 6, missing: [], sparse: false, age_days: 3 }] },
  };
  render(<LabCompleteness />);
  expect(await screen.findByRole("heading", { name: "Metabolic: 6/6, last updated 3 days ago" })).toBeInTheDocument();
  expect(screen.queryByText(t.complSparse)).toBeNull();
  const missing = screen.getByRole("heading", { name: t.complMissing }).parentElement as HTMLElement;
  expect(within(missing).getByText(t.complNone)).toBeInTheDocument();
});

test("a panel with no dated result says so and shows no age", async () => {
  reply = { status: 200, body: { panels: [{ ...sparse, age_days: null, last_collected_at: null }] } };
  render(<LabCompleteness />);
  expect(
    await screen.findByRole("heading", { name: "Metabolic: 6/13, last updated no dated result yet" }),
  ).toBeInTheDocument();
});

test("relative time is days up to 30, whole months after", () => {
  expect(relativeAge(0, "en")).toBe("today");
  expect(relativeAge(30, "en")).toBe("30 days ago");
  expect(relativeAge(31, "en")).toBe("last month");
  expect(relativeAge(59, "en")).toBe("last month");
  expect(relativeAge(60, "en")).toBe("2 months ago");
});

test("a two-word panel name gives the section an accessible name", async () => {
  reply = { status: 200, body: { panels: [{ ...sparse, name: "Group A" }] } };
  render(<LabCompleteness />);
  expect(
    await screen.findByRole("region", { name: "Group A: 6/13, last updated 4 months ago" }),
  ).toBeInTheDocument();
});

test("a future date is said in plain words, not as 'in 5 days'", async () => {
  reply = { status: 200, body: { panels: [{ ...sparse, age_days: -5 }] } };
  render(<LabCompleteness />);
  expect(
    await screen.findByRole("heading", { name: `Metabolic: 6/13, last updated ${t.complFuture}` }),
  ).toBeInTheDocument();
});

test("no panels says plainly that no groupings exist yet", async () => {
  reply = { status: 200, body: { panels: [] } };
  render(<LabCompleteness />);
  expect(await screen.findByText(t.complEmpty)).toBeInTheDocument();
});

test("401 points to sign-in", async () => {
  reply = { status: 401, body: {} };
  render(<LabCompleteness />);
  expect(await screen.findByText(new RegExp(t.complSignIn))).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
});

test("a server error is said in plain words and can be retried", async () => {
  reply = { status: 500, body: {} };
  render(<LabCompleteness />);
  expect(await screen.findByText(t.complError)).toBeInTheDocument();
  reply = { status: 200, body: { panels: [sparse] } };
  await userEvent.setup().click(screen.getByRole("button", { name: t.complRetry }));
  expect(await screen.findByText(t.complSparse)).toBeInTheDocument();
  expect(calls).toBe(2);
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1 })));
});

test("only numbers returned by the API appear", async () => {
  render(<LabCompleteness />);
  const h = await screen.findByRole("heading", { level: 2 });
  expect(h.textContent).toBe("Metabolic: 6/13, last updated 4 months ago");
  expect(screen.queryByText(/%/)).toBeNull();
});

test("the page has no axe violations", async () => {
  const { container } = render(<LabCompleteness />);
  await screen.findByRole("heading", { level: 2 });
  const results = await axe.run(container);
  expect(results.violations).toEqual([]);
});

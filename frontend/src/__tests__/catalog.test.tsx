// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { afterEach, beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, within } from "@testing-library/react";
import axe from "axe-core";
import entryFixture from "../../e2e/fixtures/catalog-entry.json";
import crossFixture from "../../e2e/fixtures/catalog-cross.json";
import listFixture from "../../e2e/fixtures/catalog.json";
import { CatalogEntry } from "@/components/CatalogEntry";
import { SourceText } from "@/components/SourceText";
import { firstSentence, slugFromPath } from "@/lib/catalog";

jest.doMock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(window.location.search),
}));

// Loaded after the mock above; jest.mock is not hoisted with @jest/globals.
/* eslint-disable @typescript-eslint/no-require-imports */
const { CatalogBrowse } = require("@/components/CatalogBrowse") as typeof import("@/components/CatalogBrowse");
const { CatalogEffects, CatalogMarkers, CatalogStudy } =
  require("@/components/CatalogCross") as typeof import("@/components/CatalogCross");
/* eslint-enable @typescript-eslint/no-require-imports */

const all = [...entryFixture.responses, ...crossFixture.responses, ...listFixture.responses];
let changed: Record<string, { status: number; body: unknown }> = {};
let asked: string[] = [];

beforeEach(() => {
  changed = {};
  asked = [];
  global.fetch = jest.fn(async (url: unknown) => {
    const u = new URL(String(url));
    asked.push(u.pathname + u.search);
    const r = changed[u.pathname] ?? all.find((x) => x.pathname === u.pathname) ?? { status: 404, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});
afterEach(() => window.history.replaceState(null, "", "/"));

const open = (path: string) => window.history.replaceState(null, "", path);
const entry = entryFixture.responses[0].body as Record<string, unknown>;
const ENTRY = "/api/catalog/entries/placeholder-a/";

async function noViolations(container: Element) {
  const found = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(found.violations.map((v) => v.id)).toEqual([]);
}

// scenario: evidence-catalog::from-a-category-to-an-entry-and-back
test("the catalog leads to a category, the category to its entries", async () => {
  open("/catalog");
  const first = render(<CatalogBrowse />);
  expect(await screen.findByRole("link", { name: "Placeholder category (1)" })).toHaveAttribute(
    "href",
    "/catalog?category=section%3Aisolates",
  );
  await noViolations(first.container);
  first.unmount();
  open("/catalog?category=section:isolates");
  render(<CatalogBrowse />);
  expect(await screen.findByRole("link", { name: "Placeholder A" })).toHaveAttribute("href", "/catalog/placeholder-a");
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Placeholder category");
  expect(asked).toContain("/api/catalog/entries/?category=section%3Aisolates");
  expect(screen.getByText("An invented conclusion.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Next page" })).toHaveAttribute(
    "href",
    "/catalog?category=section%3Aisolates&page=2",
  );
});

// scenario: evidence-catalog::a-level-is-readable-without-colour
// scenario: evidence-catalog::from-a-category-to-an-entry-and-back
test("an entry shows source, levels in words, markers, studies and the way back", async () => {
  open("/catalog/placeholder-a");
  const { container } = render(<CatalogEntry />);
  expect(await screen.findByRole("heading", { level: 1 })).toBeInTheDocument();
  expect(await screen.findByText(/Evidence review by Evipedia \(Forever Healthy Foundation\), CC BY 4.0/)).toHaveTextContent(
    "2026-01-03",
  );
  const benefits = screen.getByRole("region", { name: "Benefits" });
  expect(within(benefits).getByRole("heading", { name: "Medium (1)" })).toBeInTheDocument();
  expect(within(benefits).getByRole("heading", { name: "High (0)" })).toBeInTheDocument();
  expect(within(benefits).getByText(/Studies disagree/)).toBeInTheDocument();
  expect(screen.getByText(/Not central to: Hair Regrowth/)).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "none | stated" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Placeholder category" })).toHaveAttribute(
    "href",
    "/catalog?category=section%3Aisolates",
  );
  expect(container.querySelector("a[href='/catalog/studies?id=7']")).not.toBeNull();
  await noViolations(container);
});

// scenario: evidence-catalog::a-plant-has-no-compound-code
test("'No single compound' is said only when the API says so", async () => {
  open("/catalog/placeholder-a");
  const first = render(<CatalogEntry />);
  expect(await screen.findByText("No single compound")).toBeInTheDocument();
  first.unmount();
  changed[ENTRY] = { status: 200, body: { ...entry, no_single_compound: false } };
  render(<CatalogEntry />);
  expect(await screen.findByRole("region", { name: "Conclusion" })).toBeInTheDocument();
  expect(screen.queryByText("No single compound")).toBeNull();
});

test("a withdrawn entry and an unknown shape say so", async () => {
  changed[ENTRY] = { status: 200, body: { ...entry, state: "withdrawn", structure_ok: false, findings: [] } };
  open("/catalog/placeholder-a");
  render(<CatalogEntry />);
  expect(await screen.findByText(/no longer publishes this review/)).toBeInTheDocument();
  expect(screen.getByText(/shown whole/)).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Benefits" })).toBeNull();
});

test.each([
  [404, "This page of the catalog does not exist."],
  [429, "Too many requests. Wait a minute and try again."],
  [500, "The catalog could not be read. Try again."],
])("a %s answer is said in plain words", async (status, sentence) => {
  changed[ENTRY] = { status, body: {} };
  open("/catalog/placeholder-a");
  render(<CatalogEntry />);
  expect(await screen.findByRole("alert")).toHaveTextContent(sentence);
});

test("an empty catalog says so", async () => {
  const body = listFixture.responses[0].body as Record<string, unknown>;
  changed["/api/catalog/"] = { status: 200, body: { ...body, loaded_at: null, entries: 0, categories: [], latest: [] } };
  open("/catalog");
  render(<CatalogBrowse />);
  expect(await screen.findByText("The catalog has not been loaded yet.")).toBeInTheDocument();
});

// scenario: evidence-catalog::from-an-effect-to-the-interventions
test("an effect leads to the interventions, with the level", async () => {
  open("/catalog/effects?q=effect&side=benefit&level=medium&other=1");
  const { container } = render(<CatalogEffects />);
  expect(await screen.findByRole("link", { name: "Placeholder A" })).toBeInTheDocument();
  expect(screen.getByText(/Evidence level: Medium/)).toBeInTheDocument();
  expect(asked).toEqual(["/api/catalog/findings/?q=effect&side=benefit&level=medium"]);
  await noViolations(container);
});

// scenario: evidence-catalog::from-a-marker-to-the-interventions
test("a marker leads to the interventions, with the reason", async () => {
  open("/catalog/markers?q=marker");
  const { container } = render(<CatalogMarkers />);
  expect(await screen.findByRole("link", { name: "Placeholder A" })).toBeInTheDocument();
  expect(screen.getByText("invented")).toBeInTheDocument();
  await noViolations(container);
});

test("a study leads to the entries that cite it", async () => {
  open("/catalog/studies?id=7");
  const { container } = render(<CatalogStudy />);
  expect(await screen.findByRole("heading", { name: "Study: PubMed 1" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Placeholder A" })).toBeInTheDocument();
  await noViolations(container);
});

// scenario: evidence-catalog::outside-text-cannot-run-code
test("outside text cannot run code", () => {
  const text = [
    "<script>alert(1)</script><img src=x onerror=alert(1)> p<0.05 <!-- hidden -->",
    "[bad](javascript:alert(1)) [plain](http://example.org) [good](https://example.org/a)",
  ].join("\n\n");
  const { container } = render(<SourceText text={text} label="x" />);
  expect(container.querySelector("script, img, iframe")).toBeNull();
  expect(container).toHaveTextContent("p<0.05");
  expect(container).not.toHaveTextContent("hidden");
  expect([...container.querySelectorAll("a")].map((a) => a.getAttribute("href"))).toEqual(["https://example.org/a"]);
});

test("addresses and first sentences are read as written", () => {
  expect(slugFromPath("/catalog/17_dmag/")).toBe("17_dmag");
  expect(slugFromPath("/catalog")).toBeNull();
  expect(firstSentence("About 1.5 mg was used. Then more.")).toBe("About 1.5 mg was used.");
  expect(firstSentence("No stop")).toBe("No stop");
});

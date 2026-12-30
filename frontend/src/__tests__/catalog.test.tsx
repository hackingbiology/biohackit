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
import { SourceText } from "@/components/SourceText";
import { firstSentence, slugFromPath, versionNumber } from "@/lib/catalog";

jest.doMock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(window.location.search),
}));

// Loaded after the mock above; jest.mock is not hoisted with @jest/globals.
/* eslint-disable @typescript-eslint/no-require-imports */
const { CatalogBrowse } = require("@/components/CatalogBrowse") as typeof import("@/components/CatalogBrowse");
const { CatalogEntry } = require("@/components/CatalogEntry") as typeof import("@/components/CatalogEntry");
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
  changed[ENTRY] = { status: 200, body: { ...entry, codes: [], no_single_compound: true } };
  const first = render(<CatalogEntry />);
  expect(await screen.findByText("No single compound")).toBeInTheDocument();
  expect(screen.queryByText("No code is stored for this entry.")).toBeNull();
  first.unmount();
  changed[ENTRY] = { status: 200, body: { ...entry, codes: [], no_single_compound: false } };
  render(<CatalogEntry />);
  expect(await screen.findByText("No code is stored for this entry.")).toBeInTheDocument();
  expect(screen.queryByText("No single compound")).toBeNull();
});

// scenario: evidence-catalog::codes-carry-their-source-and-date
test("each code shows its system, source and date; only an https source is a link; provisional is a sentence", async () => {
  const codes = [
    ...(entry.codes as object[]),
    { system: "atc", code: "0000-C", source: "http://example.org/plain", fetched_on: "2026-01-06", provisional: false },
    { system: "rxcui", code: "0000-D", source: "javascript:alert(1)", fetched_on: "2026-01-07", provisional: false },
  ];
  changed[ENTRY] = { status: 200, body: { ...entry, codes } };
  open("/catalog/placeholder-a");
  render(<CatalogEntry />);
  const region = await screen.findByRole("region", { name: "Codes" });
  const items = within(region).getAllByRole("listitem");
  expect(items).toHaveLength(4);
  expect(items[0]).toHaveTextContent("PubChem CID: 0000-A");
  expect(items[0]).toHaveTextContent("Taken on 2026-01-04");
  expect(items[0]).toHaveTextContent("Provisional: not yet confirmed by a reviewer.");
  const links = within(region).getAllByRole("link");
  expect(links).toHaveLength(1);
  expect(links[0].getAttribute("href")).toMatch(/^https:\/\/example\.org\//);
  expect(items[1]).toHaveTextContent("UNII: 0000-B");
  expect(items[1]).toHaveTextContent("Source: Invented label, not a real citation");
  expect(items[1]).not.toHaveTextContent("Provisional");
  expect(items[2]).toHaveTextContent("Source: http://example.org/plain");
  expect(items[3]).toHaveTextContent("Source: javascript:alert(1)");
  expect(within(region).queryByText(/codes stored today/)).toBeNull();
});

// scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
// scenario: evidence-catalog::from-a-category-to-an-entry-and-back
test("the history lists the stored versions, each with its address", async () => {
  open("/catalog/placeholder-a");
  render(<CatalogEntry />);
  const history = await screen.findByRole("region", { name: "History" });
  const now = await within(history).findByRole("link", { name: "Version 2: text of 2026-01-02, stored here on 2026-01-06" });
  expect(now).toHaveAttribute("href", "/catalog/placeholder-a");
  expect(now).toHaveAttribute("aria-current", "page");
  expect(now.parentElement).toHaveTextContent("current version");
  const old = within(history).getByRole("link", { name: "Version 1: text of 2025-12-02, stored here on 2025-12-06" });
  expect(old).toHaveAttribute("href", "/catalog/placeholder-a?version=1");
  expect(old).not.toHaveAttribute("aria-current");
  expect(old.parentElement).not.toHaveTextContent("current version");
  expect(screen.queryByText(/old version of this review/)).toBeNull();
});

test("a history that cannot be read says so and the entry stays readable", async () => {
  changed[`${ENTRY}versions/`] = { status: 500, body: {} };
  open("/catalog/placeholder-a");
  render(<CatalogEntry />);
  expect(await screen.findByText("The list of versions could not be read. Try again later.")).toHaveAttribute("role", "alert");
  expect(screen.getByRole("region", { name: "Conclusion" })).toBeInTheDocument();
});

// scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
// scenario: evidence-catalog::a-changed-review-keeps-its-old-version
test("?version=1 asks for that version, says that it is old and links to the current one", async () => {
  open("/catalog/placeholder-a?version=1");
  const { container } = render(<CatalogEntry />);
  expect(await screen.findByText("An invented older conclusion.")).toBeInTheDocument();
  expect(asked).toContain(`${ENTRY}versions/1/`);
  expect(asked).not.toContain(ENTRY);
  expect(screen.getByText("This is an old version of this review, of 2025-12-02.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Open the current version" })).toHaveAttribute("href", "/catalog/placeholder-a");
  expect(screen.getByText(/codes stored today, not those of the day/)).toBeInTheDocument();
  await within(screen.getByRole("region", { name: "History" })).findAllByRole("link");
  await noViolations(container);
});

// scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
test("going from an old version to the current one drops the old text", async () => {
  open("/catalog/placeholder-a?version=1");
  const { rerender } = render(<CatalogEntry />);
  expect(await screen.findByText("An invented older conclusion.")).toBeInTheDocument();
  open("/catalog/placeholder-a");
  rerender(<CatalogEntry />);
  expect(screen.queryByText("An invented older conclusion.")).toBeNull();
  expect(await screen.findByText(/An invented conclusion\./)).toBeInTheDocument();
  expect(screen.queryByText(/old version of this review/)).toBeNull();
});

// scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
test.each(["abc", "0", "-1", "1.5", "", "99999999999999999999"])("?version=%s is not a page, and nothing is asked", async (wrong) => {
  open(`/catalog/placeholder-a?version=${wrong}`);
  render(<CatalogEntry />);
  expect(await screen.findByRole("alert")).toHaveTextContent("This page of the catalog does not exist.");
  expect(asked).toEqual([]);
});

// scenario: evidence-catalog::an-old-version-is-readable-from-the-entry
test("a version that is not stored is not a page", async () => {
  open("/catalog/placeholder-a?version=9");
  render(<CatalogEntry />);
  expect(await screen.findByRole("alert")).toHaveTextContent("This page of the catalog does not exist.");
  expect(asked).toEqual([`${ENTRY}versions/9/`]);
});

// scenario: evidence-catalog::an-entry-starts-a-protocol-draft
test("'Add to a protocol' is offered only for a live entry with a linked substance", async () => {
  open("/catalog/placeholder-a");
  const first = render(<CatalogEntry />);
  expect(await screen.findByRole("link", { name: "Add to a protocol" })).toHaveAttribute(
    "href",
    "/protocols/new?entry=placeholder-a",
  );
  first.unmount();
  for (const change of [{ substance: null, codes: [] }, { state: "withdrawn" }]) {
    changed[ENTRY] = { status: 200, body: { ...entry, ...change } };
    const shown = render(<CatalogEntry />);
    expect(await screen.findByRole("region", { name: "Conclusion" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Add to a protocol" })).toBeNull();
    shown.unmount();
  }
});

test("only the last version of a withdrawn entry is called the last one", async () => {
  const old = entryFixture.responses.find((r) => r.pathname === `${ENTRY}versions/1/`)?.body;
  changed[`${ENTRY}versions/1/`] = { status: 200, body: { ...old, state: "withdrawn" } };
  open("/catalog/placeholder-a?version=1");
  render(<CatalogEntry />);
  expect(await screen.findByText(/no longer publishes this review/)).not.toHaveTextContent("last version we hold");
});

test("a withdrawn entry and an unknown shape say so", async () => {
  changed[ENTRY] = { status: 200, body: { ...entry, state: "withdrawn", structure_ok: false, findings: [] } };
  open("/catalog/placeholder-a");
  render(<CatalogEntry />);
  expect(await screen.findByText(/no longer publishes this review/)).toHaveTextContent("This is the last version we hold.");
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
  expect(versionNumber("12")).toBe(12);
  expect(versionNumber("01")).toBeNull();
  expect(firstSentence("About 1.5 mg was used. Then more.")).toBe("About 1.5 mg was used.");
  expect(firstSentence("No stop")).toBe("No stop");
});

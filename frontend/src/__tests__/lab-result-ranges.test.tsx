// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach, afterEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render as plainRender, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { LabReportView as LabReportPage } from "@/components/LabReportView";
import { dashboardStrings, labStrings, type Locale } from "@/lib/i18n";

// The view reads its id from the browser URL.
function render(ui: React.ReactElement) {
  window.history.pushState({}, "", "/labs/reports/9");
  return plainRender(ui);
}

const result = (id: number) => ({
  id,
  loinc_code: `code-${id}`,
  laboratory: "Lab A",
  method: "",
  device: "",
  collected_at: null,
  reported_at: null,
  reported_value: "5.10",
  reported_unit: "xa/L",
  normalised_value: null,
  normalised_unit: "",
  validation_state: "entered",
  aggregation_eligible: false,
  plausibility: { status: "not_checked", range_source: null },
});

const report = (ids: number[]) => ({
  id: 9,
  origin: "manual",
  laboratory: "Lab A",
  original_retained: false,
  results: ids.map(result),
});

const refSource = { name: "Ref Source", version: "2", url: "https://example.org/ref" };
const optSource = { name: "Opt Source", version: "1", url: "https://example.org/opt" };

const ranges = (extra: Record<string, unknown> = {}) => ({
  result_id: 1,
  reported_value: "5.10",
  reported_unit: "xa/L",
  reference_range: {
    status: "inside",
    low: "3.0",
    high: "6.0",
    unit: "xa/L",
    source: refSource,
    lab: "",
    method: "",
    population: "adults",
    evidence_grade: "B",
  },
  optimal_range: {
    status: "above",
    low: "3.5",
    high: "4.5",
    unit: "xa/L",
    source: optSource,
    population: "healthy adults",
    endpoint: "all-cause mortality",
    evidence_grade: "A",
    last_reviewed: "2026-05-01",
  },
  safety_threshold: { status: "no_range" },
  comparison_value: "5.10",
  comparison_unit: "xa/L",
  converted: false,
  conversion_source: null,
  ...extra,
});

type Reply = { status: number; body: unknown };
let byResult: Record<number, Reply> = {};
let reportReply: Reply;

beforeEach(() => {
  document.cookie = "csrftoken=tok123";
  byResult = {};
  reportReply = { status: 200, body: report([1]) };
  global.fetch = jest.fn(async (url: unknown) => {
    const u = String(url);
    const m = u.match(/results\/(\d+)\/ranges\//);
    const r = m ? (byResult[Number(m[1])] ?? { status: 500, body: {} }) : reportReply;
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

afterEach(() => {
  jest.restoreAllMocks();
});

async function section(title: string, index = 0) {
  const headings = await screen.findAllByRole("heading", { name: title });
  const region = headings[index].closest('[role="group"]');
  if (!region) throw new Error("no group");
  return region as HTMLElement;
}

test("reference and optimal show different words in separate sections", async () => {
  // scenario: biomarkers-and-labs::a-value-near-the-optimal-edge-but-within-reference
  byResult[1] = { status: 200, body: ranges() };
  render(<LabReportPage />);
  const ref = await section("Laboratory reference range");
  const opt = await section("Longevity-optimal range");
  expect(within(ref).getByText("Inside the range")).toBeInTheDocument();
  expect(within(ref).queryByText("Above the range")).toBeNull();
  expect(within(opt).getByText("Above the range")).toBeInTheDocument();
  expect(within(opt).queryByText("Inside the range")).toBeNull();
  expect(within(opt).getByText(/From 3\.5 xa\/L to 4\.5 xa\/L/)).toBeInTheDocument();
  expect(within(opt).getByRole("link", { name: "Opt Source 1" })).toHaveAttribute(
    "href",
    "https://example.org/opt",
  );
  expect(await section("Safety threshold")).toHaveTextContent("No range available");
});

test("opening About this optimal range shows its provenance", async () => {
  // scenario: biomarkers-and-labs::inspecting-an-optimal-range
  byResult[1] = { status: 200, body: ranges() };
  render(<LabReportPage />);
  const opt = await section("Longevity-optimal range");
  await userEvent.click(within(opt).getByText("About this optimal range"));
  const details = opt.querySelector("details") as HTMLDetailsElement;
  expect(details.open).toBe(true);
  expect(details).toHaveTextContent("Source: Opt Source 1");
  expect(details).toHaveTextContent("Population: healthy adults");
  expect(details).toHaveTextContent("Endpoint: all-cause mortality");
  expect(details).toHaveTextContent("Evidence grade: A");
  expect(details).toHaveTextContent("Last reviewed: 2026-05-01");
});

test("no optimal range shows no bounds and no provenance control", async () => {
  byResult[1] = {
    status: 200,
    body: ranges({ optimal_range: { status: "no_range" } }),
  };
  render(<LabReportPage />);
  const opt = await section("Longevity-optimal range");
  expect(within(opt).getByText("No optimal range available")).toBeInTheDocument();
  expect(within(opt).queryByText(/From /)).toBeNull();
  expect(screen.queryByText("About this optimal range")).toBeNull();
});

test("several safety thresholds are reported as none chosen", async () => {
  byResult[1] = {
    status: 200,
    body: ranges({
      safety_threshold: { status: "no_range", reason: "ambiguous_several_thresholds" },
    }),
  };
  render(<LabReportPage />);
  const safety = await section("Safety threshold");
  expect(safety).toHaveTextContent("Several thresholds exist, none chosen");
});

test("not comparable is said in words and keeps bounds, source and provenance", async () => {
  const base = ranges();
  byResult[1] = {
    status: 200,
    body: ranges({
      reference_range: {
        ...base.reference_range,
        status: "not_comparable",
        reason: "no_value_in_analyte_unit",
      },
      optimal_range: {
        ...base.optimal_range,
        status: "not_comparable",
        reason: "no_value_in_analyte_unit",
      },
    }),
  };
  render(<LabReportPage />);
  const ref = await section("Laboratory reference range");
  expect(ref).toHaveTextContent("Cannot compare: no value in the analyte's unit");
  expect(within(ref).getByText(/From 3\.0 xa\/L to 6\.0 xa\/L/)).toBeInTheDocument();
  expect(within(ref).getByRole("link", { name: "Ref Source 2" })).toBeInTheDocument();
  const opt = await section("Longevity-optimal range");
  expect(opt).toHaveTextContent("Cannot compare: no value in the analyte's unit");
  expect(within(opt).getByText("About this optimal range")).toBeInTheDocument();
});

test("a converted comparison names the stored value and its source", async () => {
  byResult[1] = {
    status: 200,
    body: ranges({
      converted: true,
      comparison_value: "5.1",
      comparison_unit: "ya/L",
      conversion_source: { name: "Conv Source", version: "3", url: "https://example.org/c" },
    }),
  };
  render(<LabReportPage />);
  expect(
    await screen.findByText(
      "Compared using the stored normalised value 5.1 ya/L (conversion source: Conv Source 3)",
    ),
  ).toBeInTheDocument();
});

test("a null bound is worded as no limit", async () => {
  byResult[1] = {
    status: 200,
    body: ranges({
      reference_range: {
        status: "inside",
        low: null,
        high: "6.0",
        unit: "xa/L",
        source: refSource,
      },
    }),
  };
  render(<LabReportPage />);
  const ref = await section("Laboratory reference range");
  expect(ref).toHaveTextContent("From no lower limit to 6.0 xa/L");
});

test("a failed ranges call for one result keeps the others", async () => {
  reportReply = { status: 200, body: report([1, 2]) };
  byResult[1] = { status: 404, body: {} };
  byResult[2] = { status: 200, body: ranges() };
  render(<LabReportPage />);
  expect(await screen.findByText("Ranges for this result were not found.")).toBeInTheDocument();
  const ref = await section("Laboratory reference range");
  expect(within(ref).getByText("Inside the range")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Lab report 9" })).toBeInTheDocument();
});

test("two results with the same range names repeat no landmark", async () => {
  reportReply = { status: 200, body: report([1, 2]) };
  byResult[1] = byResult[2] = { status: 200, body: ranges() };
  render(<LabReportPage />);
  expect(await screen.findAllByRole("group", { name: "Safety threshold" })).toHaveLength(2);
  expect(screen.queryByRole("region", { name: "Safety threshold" })).toBeNull();
});

test("a source url that is not http(s) is not a link", async () => {
  byResult[1] = {
    status: 200,
    body: ranges({
      reference_range: {
        status: "inside",
        low: "3.0",
        high: "6.0",
        unit: "xa/L",
        source: { name: "Bad Source", version: "1", url: "javascript:alert(1)" },
      },
    }),
  };
  render(<LabReportPage />);
  const ref = await section("Laboratory reference range");
  expect(within(ref).getByText(/Bad Source 1/)).toBeInTheDocument();
  expect(within(ref).queryByRole("link")).toBeNull();
  expect(ref.querySelector("a")).toBeNull();
});

const LOCALES: Locale[] = ["en", "it", "zh"];

function setLanguage(locale: Locale) {
  jest.spyOn(window.navigator, "languages", "get").mockReturnValue([locale]);
}

/** The value and its unit stay on the page, and no range is said to be fine. */
function expectValueWithoutVerdict(region: HTMLElement, locale: Locale) {
  expect(screen.getAllByText(/5\.10/)[0]).toBeVisible();
  expect(screen.getAllByText(/xa\/L/)[0]).toBeVisible();
  const t = labStrings[locale];
  for (const verdict of [t.statusInside, t.statusBelow, t.statusAbove]) {
    expect(within(region).queryByText(verdict)).toBeNull();
  }
}

const REASONS = [
  ["reference_range", "no_reference_range"],
  ["reference_range", "no_range_for_person"],
  ["reference_range", "range_contested"],
  ["safety_threshold", "no_safety_threshold"],
  ["safety_threshold", "threshold_contested"],
] as const;

// scenario: terminology-reference-data::a-value-without-a-range-is-still-shown
// scenario: terminology-reference-data::critical-values-that-are-not-checked-are-named
// scenario: terminology-reference-data::a-range-for-other-people-is-not-borrowed
// scenario: terminology-reference-data::a-contested-range-is-not-used
test.each(LOCALES.flatMap((locale) => REASONS.map(([key, reason]) => [locale, key, reason] as const)))(
  "%s: %s without a row says why (%s)",
  async (locale, key, reason) => {
    setLanguage(locale);
    byResult[1] = { status: 200, body: ranges({ [key]: { status: "no_range", reason } }) };
    render(<LabReportPage />);
    const t = labStrings[locale];
    const sentence = dashboardStrings[locale].code[reason];
    expect(await screen.findByText(sentence)).toBeVisible();
    const region = await section(key === "reference_range" ? t.rangeReference : t.rangeSafety);
    expect(within(region).getByText(sentence)).toBeVisible();
    expectValueWithoutVerdict(region, locale);
  },
);

const SIDES = LOCALES.flatMap((locale): [Locale, "low" | "high"][] => [
  [locale, "high"],
  [locale, "low"],
]);

// scenario: terminology-reference-data::a-value-beyond-the-missing-side-is-not-called-inside
test.each(SIDES)("%s: a threshold without a %s bound names the side not checked", async (locale, side) => {
  setLanguage(locale);
  const threshold = {
    status: "threshold_one_side_only",
    low: side === "high" ? "1.0" : null,
    high: side === "low" ? "9.0" : null,
    unit: "xa/L",
    source: refSource,
    unchecked_side: side,
  };
  byResult[1] = { status: 200, body: ranges({ safety_threshold: threshold }) };
  render(<LabReportPage />);
  const sentence = dashboardStrings[locale].code[`unchecked_side_${side}`];
  expect(await screen.findByText(sentence)).toBeVisible();
  expectValueWithoutVerdict(await section(labStrings[locale].rangeSafety), locale);
});

test("the English sentence names the missing side", () => {
  const { code } = dashboardStrings.en;
  expect(code.unchecked_side_high).toContain("no limit for values that are too high");
  expect(code.unchecked_side_low).toContain("no limit for values that are too low");
});

test.each([
  ["below", "Below the range"],
  ["not_comparable", "Cannot compare: no value in the analyte's unit"],
])("a one-sided threshold that answers %s says it and the side not checked", async (status, words) => {
  byResult[1] = {
    status: 200,
    body: ranges({
      safety_threshold: {
        status,
        low: "6.0",
        high: null,
        unit: "xa/L",
        source: refSource,
        unchecked_side: "high",
      },
    }),
  };
  render(<LabReportPage />);
  const safety = await section("Safety threshold");
  expect(within(safety).getByText(words)).toBeVisible();
  expect(within(safety).getByText(dashboardStrings.en.code.unchecked_side_high)).toBeVisible();
});

// scenario: terminology-reference-data::a-threshold-with-a-low-and-a-high-bound
test("a threshold with both bounds says inside and names no side", async () => {
  byResult[1] = {
    status: 200,
    body: ranges({
      safety_threshold: {
        status: "inside",
        low: "1.0",
        high: "9.0",
        unit: "xa/L",
        source: refSource,
        unchecked_side: null,
      },
    }),
  };
  render(<LabReportPage />);
  const safety = await section("Safety threshold");
  expect(within(safety).getByText("Inside the range")).toBeVisible();
  expect(safety).not.toHaveTextContent("We only check");
});

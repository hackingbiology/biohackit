// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render as plainRender, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { LabReportView } from "@/components/LabReportView";
import { labStrings } from "@/lib/i18n";

const t = labStrings.en;

function render() {
  window.history.pushState({}, "", "/labs/reports/9");
  return plainRender(<LabReportView />);
}

// Placeholder values only: the code, units and sources are not real.
const result = {
  id: 1,
  loinc_code: "0000-0",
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
};
const stored = { id: 9, origin: "manual", laboratory: "Lab A", original_retained: false, results: [result] };
const source = { name: "Source X", version: "1", url: "https://example.org/x" };

type Reply = { status: number; body: unknown };
let convert: Reply;
let calculated: Reply;
let urls: string[];

beforeEach(() => {
  document.cookie = "csrftoken=tok123";
  urls = [];
  convert = { status: 500, body: {} };
  calculated = { status: 200, body: { report_id: 9, markers: [], note: "no_definitions_stored" } };
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const u = String(url);
    urls.push(u);
    let r: Reply = { status: 200, body: stored };
    if (init?.method === "PATCH") r = { status: 200, body: { ...result, validation_state: "disputed" } };
    else if (u.includes("/convert/")) r = convert;
    else if (u.includes("/calculated/")) r = calculated;
    else if (u.includes("/ranges/")) r = { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

async function ask(unit: string) {
  const user = userEvent.setup();
  render();
  const input = await screen.findByLabelText("Unit to show result 1 (0000-0) in");
  await user.type(input, unit);
  await user.click(screen.getByRole("button", { name: t.convButton }));
  return user;
}

const conversion = (extra: Record<string, unknown>) => ({
  result_id: 1,
  reported_value: "5.100000",
  reported_unit: "xa/L",
  value: "5.100000",
  unit: "xa/L",
  converted: false,
  reason: "no_conversion_known",
  conversion_source: null,
  ...extra,
});

test("a converted value is shown with its unit and the reported value stays on screen", async () => {
  // scenario: biomarkers-and-labs::a-us-unit-result-is-shown-in-si
  // scenario: biomarkers-and-labs::a-converted-result-keeps-its-reported-value-on-the-report-page
  convert = {
    status: 200,
    body: conversion({ value: "7.650000000000000000", unit: "ya/L", converted: true, reason: null, conversion_source: source }),
  };
  await ask("ya/L");
  const status = await screen.findByText("In ya/L: 7.650000000000000000");
  expect(status.closest("[role=status]")).toHaveTextContent("Conversion source: Source X 1");
  expect(urls.some((u) => u.endsWith("/api/labs/results/1/convert/?unit=ya%2FL"))).toBe(true);
  // The reported value and unit are still shown.
  expect(screen.getAllByText("Reported: 5.10 xa/L").length).toBeGreaterThan(0);
  expect(screen.getAllByRole("cell", { name: "5.10" }).length).toBeGreaterThan(0);
});

test("converted null shows the value as reported and says no conversion is known", async () => {
  // scenario: biomarkers-and-labs::no-conversion-known
  // scenario: biomarkers-and-labs::no-conversion-known-is-said-in-plain-words-on-the-report-page
  convert = { status: 200, body: conversion({}) };
  await ask("zz");
  expect(await screen.findByText(t.convNone)).toBeInTheDocument();
  expect(screen.queryByText(/^In zz:/)).toBeNull();
  expect(screen.getAllByText("Reported: 5.10 xa/L").length).toBeGreaterThan(0);
});

test("asking for the reported unit says so", async () => {
  convert = { status: 200, body: conversion({ reason: "same_unit" }) };
  await ask("xa/L");
  expect(await screen.findByText(t.convSame)).toBeInTheDocument();
});

test("an empty unit sends nothing and names the problem", async () => {
  const user = userEvent.setup();
  render();
  await user.click(await screen.findByRole("button", { name: t.convButton }));
  expect(await screen.findByText(t.convNeed)).toBeInTheDocument();
  expect(urls.some((u) => u.includes("/convert/"))).toBe(false);
});

test.each([
  [400, { unit: "Unknown unit." }, "Unknown unit."],
  [404, { detail: "Not found." }, t.convNotFound],
  [429, { detail: "Request was throttled." }, t.convTooMany],
  [500, {}, t.convError],
])("a %i answer is shown in plain words", async (status, body, words) => {
  convert = { status, body };
  await ask("zz");
  expect(await screen.findByText(words)).toBeInTheDocument();
  expect(screen.getAllByText("Reported: 5.10 xa/L").length).toBeGreaterThan(0);
});

const input = (role: "numerator" | "denominator", id: number) => ({
  role,
  lab_result_id: id,
  loinc_code: role === "numerator" ? "1111-1" : "2222-2",
  value_used: "10.000000",
  unit_used: "xu",
  reported_value: "10.000000",
  reported_unit: "xu",
  collected_at: "2026-01-02T03:04:05Z",
  reported_at: null,
  converted: false,
  conversion_source: null,
});

test("a calculated marker is labelled calculated and lists its inputs with their dates", async () => {
  // scenario: biomarkers-and-labs::a-ratio-is-computed-from-its-inputs
  // scenario: biomarkers-and-labs::a-calculated-marker-lists-inputs-and-dates-on-the-report-page
  calculated = {
    status: 200,
    body: {
      report_id: 9,
      markers: [
        {
          name: "Ratio R",
          calculated: true,
          source,
          status: "computed",
          value: "2.5",
          unit_note: "xu divided by yu.",
          inputs: [input("numerator", 11), input("denominator", 12)],
        },
      ],
    },
  };
  render();
  const heading = await screen.findByRole("heading", { name: /Ratio R/ });
  expect(heading).toHaveTextContent("calculated");
  const card = heading.closest("li") as HTMLElement;
  expect(card).toHaveTextContent("2.5");
  expect(card).toHaveTextContent("Numerator: result 11, 1111-1, used 10.000000 xu");
  expect(card).toHaveTextContent("collected 2026-01-02T03:04:05Z");
  expect(card).toHaveTextContent("Denominator: result 12, 2222-2");
});

test("a not computable marker shows no number and names the missing input", async () => {
  // scenario: biomarkers-and-labs::a-missing-input-yields-no-value
  // scenario: biomarkers-and-labs::a-not-computable-marker-shows-no-value-on-the-report-page
  calculated = {
    status: 200,
    body: {
      report_id: 9,
      markers: [
        { name: "Ratio R", calculated: true, source: { ...source, version: "" }, status: "not_computable", value: null, reasons: ["missing_input:denominator"] },
      ],
    },
  };
  render();
  const heading = await screen.findByRole("heading", { name: /Ratio R/ });
  const card = heading.closest("li") as HTMLElement;
  expect(card).toHaveTextContent(t.calcNotComputable);
  expect(card).toHaveTextContent(t.calcReasons["missing_input:denominator"]);
  expect(within(card).queryByText(/\d/)).toBeNull();
});

test("no stored definition gives the plain empty state", async () => {
  render();
  expect(await screen.findByText(t.calcEmpty)).toBeInTheDocument();
});

test.each([
  [401, t.calcSignIn],
  [404, t.calcNotFound],
  [429, t.calcTooMany],
  [500, t.calcError],
])("a %i answer for the markers is shown in plain words", async (status, words) => {
  calculated = { status, body: {} };
  render();
  expect(await screen.findByText(words)).toBeInTheDocument();
});

const computedMarker = (inputs: unknown[]) => ({
  name: "Ratio R",
  calculated: true,
  source,
  status: "computed",
  value: "2.5",
  unit_note: "xu divided by yu.",
  inputs,
});

test("a converted input names its conversion source", async () => {
  const converted = {
    ...input("numerator", 11),
    converted: true,
    conversion_source: { name: "Conv Y", version: "4", url: "https://example.org/y" },
  };
  calculated = {
    status: 200,
    body: { report_id: 9, markers: [computedMarker([converted, input("denominator", 12)])] },
  };
  render();
  const card = (await screen.findByRole("heading", { name: /Ratio R/ })).closest("li") as HTMLElement;
  expect(card).toHaveTextContent(`${t.calcInputConverted} Conv Y 4`);
  expect(card.textContent?.split(t.calcInputConverted)).toHaveLength(2);
});

test("the markers are read again after a result is disputed and no number is left", async () => {
  calculated = {
    status: 200,
    body: { report_id: 9, markers: [computedMarker([input("numerator", 11), input("denominator", 12)])] },
  };
  const user = userEvent.setup();
  render();
  const card = (await screen.findByRole("heading", { name: /Ratio R/ })).closest("li") as HTMLElement;
  expect(card).toHaveTextContent("2.5");
  calculated = {
    status: 200,
    body: {
      report_id: 9,
      markers: [
        { name: "Ratio R", calculated: true, source, status: "not_computable", value: null, reasons: ["missing_input:denominator"] },
      ],
    },
  };
  await user.click(screen.getByRole("button", { name: /Mark as possibly wrong \(result 1,/ }));
  await waitFor(() =>
    expect(screen.getByRole("heading", { name: /Ratio R/ }).closest("li")).toHaveTextContent(t.calcNotComputable),
  );
  const after = screen.getByRole("heading", { name: /Ratio R/ }).closest("li") as HTMLElement;
  expect(after).not.toHaveTextContent("2.5");
  expect(within(after).queryByText("2.5")).toBeNull();
  expect(urls.filter((u) => u.includes("/calculated/"))).toHaveLength(2);
});

test("the report page has no axe violations with both new sections", async () => {
  calculated = {
    status: 200,
    body: {
      report_id: 9,
      markers: [{ name: "Ratio R", calculated: true, source, status: "not_computable", value: null, reasons: ["missing_input:numerator"] }],
    },
  };
  render();
  await screen.findByRole("heading", { name: /Ratio R/ });
  await waitFor(() => expect(screen.queryByText(t.rangesLoading)).toBeNull());
  const res = await axe.run(document.body, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    rules: { "color-contrast": { enabled: false } },
  });
  expect(res.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach, afterEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render as plainRender, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { LabReportView } from "@/components/LabReportView";
import { PhenoAgePanel, normaliseAgeInput } from "@/components/PhenoAgePanel";
import { labExportStrings, labStrings } from "@/lib/i18n";

const x = labExportStrings.en;
const t = labStrings.en;

// Placeholder values only: the code, units and numbers are not real.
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
  validation_state: "retracted",
  aggregation_eligible: false,
  plausibility: { status: "not_checked", range_source: null },
};
const stored = { id: 9, origin: "manual", laboratory: "Lab A", original_retained: false, results: [result] };

// Raw server text with spacing and key order a re-serialisation would change.
const FHIR_TEXT = '{"resourceType": "Bundle",  "type": "collection", "entry": [], "z": 1.50}';
const OMOP_EMPTY = '{"omop_cdm_version": "5.4", "columns": ["measurement_id"], "rows": []}';

type Reply = { status: number; text: string };
let fhir: Reply;
let omop: Reply;
let pheno: Reply;
let urls: string[];
let saved: { name: string; blob: Blob }[];
let pending: Blob | null;

function reply(r: Reply): Response {
  return {
    status: r.status,
    text: async () => r.text,
    json: async () => JSON.parse(r.text) as unknown,
  } as unknown as Response;
}

beforeEach(() => {
  document.cookie = "csrftoken=tok123";
  urls = [];
  saved = [];
  pending = null;
  fhir = { status: 200, text: FHIR_TEXT };
  omop = { status: 200, text: OMOP_EMPTY };
  pheno = { status: 200, text: '{"refusal": {"reason": "analyte_not_mapped", "field": "albumin_g_per_l"}}' };
  global.fetch = jest.fn(async (url: unknown) => {
    const u = String(url);
    urls.push(u);
    if (u.includes("/fhir/")) return reply(fhir);
    if (u.includes("/omop/")) return reply(omop);
    if (u.includes("/phenoage/")) return reply(pheno);
    if (u.includes("/calculated/")) return reply({ status: 200, text: '{"report_id": 9, "markers": []}' });
    if (u.includes("/ranges/")) return reply({ status: 500, text: "{}" });
    return reply({ status: 200, text: JSON.stringify(stored) });
  }) as unknown as typeof fetch;
  URL.createObjectURL = jest.fn((b: Blob) => {
    pending = b;
    return "blob:test";
  }) as unknown as typeof URL.createObjectURL;
  URL.revokeObjectURL = jest.fn() as unknown as typeof URL.revokeObjectURL;
  jest.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
    if (pending) saved.push({ name: this.download, blob: pending });
  });
});

afterEach(() => {
  jest.restoreAllMocks();
});

function blobText(b: Blob): Promise<string> {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.readAsText(b);
  });
}

function render() {
  window.history.pushState({}, "", "/labs/reports/9");
  return plainRender(<LabReportView />);
}

async function press(name: string) {
  const user = userEvent.setup();
  render();
  await user.click(await screen.findByRole("button", { name }));
  return user;
}

test("the FHIR download saves the server text unchanged under report-<id>-fhir.json", async () => {
  // scenario: biomarkers-and-labs::owner-downloads-fhir-and-omop-from-the-report-page
  await press(x.exportFhir);
  await screen.findByText(x.exportSaved.replace("{file}", "report-9-fhir.json"));
  expect(saved).toHaveLength(1);
  expect(saved[0].name).toBe("report-9-fhir.json");
  expect(saved[0].blob.type).toBe("application/fhir+json");
  expect(await blobText(saved[0].blob)).toBe(FHIR_TEXT);
  expect(urls).toContain("http://localhost:8000/api/labs/reports/9/fhir/");
});

test("the OMOP download of an all-retracted report keeps rows [] and says all results are retracted", async () => {
  // scenario: biomarkers-and-labs::owner-downloads-fhir-and-omop-from-the-report-page
  // scenario: biomarkers-and-labs::omop-download-of-an-all-retracted-report-says-so
  await press(x.exportOmop);
  await screen.findByText(new RegExp(x.exportAllRetracted));
  expect(saved[0].name).toBe("report-9-omop.json");
  const text = await blobText(saved[0].blob);
  expect(text).toBe(OMOP_EMPTY);
  expect((JSON.parse(text) as { rows: unknown[] }).rows).toEqual([]);
});

test("an OMOP download with rows has no retracted note", async () => {
  omop = { status: 200, text: '{"omop_cdm_version": "5.4", "columns": [], "rows": [{"measurement_id": 1}]}' };
  await press(x.exportOmop);
  await screen.findByText(x.exportSaved.replace("{file}", "report-9-omop.json"));
  expect(screen.queryByText(new RegExp(x.exportAllRetracted))).toBeNull();
});

test("a failed download saves nothing and says so in plain words", async () => {
  fhir = { status: 401, text: "{}" };
  await press(x.exportFhir);
  await screen.findByText(x.exportSignIn);
  expect(saved).toHaveLength(0);
  omop = { status: 404, text: "{}" };
  await userEvent.setup().click(screen.getByRole("button", { name: x.exportOmop }));
  await screen.findByText(x.exportNotFound);
  expect(saved).toHaveLength(0);
});

async function askPheno(age: string) {
  const user = userEvent.setup();
  render();
  const input = await screen.findByLabelText(x.phenoAgeLabel);
  if (age !== "") await user.type(input, age);
  await user.click(screen.getByRole("button", { name: x.phenoCompute }));
  return user;
}

function phenoSection(): HTMLElement {
  return screen.getByRole("heading", { name: x.phenoHeading }).closest("section") as HTMLElement;
}

test("a refusal analyte_not_mapped is said in plain words with no number", async () => {
  // scenario: biomarkers-and-labs::phenoage-asked-from-the-report-page-shows-the-refusal-reason
  await askPheno("42");
  await screen.findByText(x.phenoReasons.analyte_not_mapped);
  expect(x.phenoReasons.analyte_not_mapped).toBe("Not computed: the analyte codes are not verified yet.");
  const out = within(phenoSection()).getByRole("status");
  expect(out.textContent ?? "").not.toMatch(/\d/);
  expect(urls).toContain("http://localhost:8000/api/labs/reports/9/phenoage/?age_years=42");
});

test("a 400 asks for the age as a number and shows no result", async () => {
  // scenario: biomarkers-and-labs::phenoage-with-an-age-that-is-not-a-number-asks-for-a-number
  pheno = { status: 400, text: '{"age_years": "Give age_years as a finite number."}' };
  await askPheno("forty");
  await screen.findByText("Enter your age as a number.");
  expect(screen.getByLabelText(x.phenoAgeLabel)).toHaveAttribute("aria-invalid", "true");
  expect(within(phenoSection()).getByRole("status").textContent).toBe("");
  expect(urls).toContain("http://localhost:8000/api/labs/reports/9/phenoage/?age_years=forty");
});

test("an age typed with a decimal comma (42,5) is sent with a dot", async () => {
  await askPheno("42,5");
  await screen.findByText(x.phenoReasons.analyte_not_mapped);
  expect(urls).toContain("http://localhost:8000/api/labs/reports/9/phenoage/?age_years=42.5");
});

test("only a single comma with no dot is changed into a dot", () => {
  expect(normaliseAgeInput(" 42,5 ")).toBe("42.5");
  expect(normaliseAgeInput("42.5")).toBe("42.5");
  expect(normaliseAgeInput("1,000.5")).toBe("1,000.5");
  expect(normaliseAgeInput("4,2,5")).toBe("4,2,5");
  expect(normaliseAgeInput("forty")).toBe("forty");
});

test("the age input border keeps 3:1 contrast in dark mode (WCAG 1.4.11)", async () => {
  render();
  const input = await screen.findByLabelText(x.phenoAgeLabel);
  expect(input).toHaveClass("border-slate-700", "dark:border-slate-400", "bg-transparent");
});

test("an empty age asks for a number without a request", async () => {
  await askPheno("");
  await screen.findByText(x.phenoInvalidAge);
  expect(urls.filter((u) => u.includes("/phenoage/"))).toHaveLength(0);
});

test("network, 401 and 404 errors are kept apart from the age error", async () => {
  pheno = { status: 401, text: "{}" };
  const user = await askPheno("42");
  await screen.findByText(x.phenoSignIn);
  pheno = { status: 404, text: "{}" };
  await user.click(screen.getByRole("button", { name: x.phenoCompute }));
  await screen.findByText(x.phenoNotFound);
  global.fetch = jest.fn(async () => {
    throw new Error("offline");
  }) as unknown as typeof fetch;
  await user.click(screen.getByRole("button", { name: x.phenoCompute }));
  await screen.findByText(x.phenoError);
  expect(screen.queryByText(x.phenoInvalidAge)).toBeNull();
});

test("a result shows the value and inputs exactly as the API returns them and the age is not stored", async () => {
  const body = {
    phenoage_years: 41.123456789,
    mortality_score: 0.0123,
    xb: -5.5,
    constants_version: "S2-test",
    method: "Method text",
    inputs: [{ field: "albumin_g_per_l", lab_result_id: 1, value: 45.25, unit: "g/L", converted: true }],
  };
  pheno = { status: 200, text: JSON.stringify(body) };
  const setItem = jest.spyOn(Storage.prototype, "setItem");
  plainRender(<PhenoAgePanel reportId={9} x={x} />);
  const user = userEvent.setup();
  await user.type(screen.getByLabelText(x.phenoAgeLabel), "42.5");
  await user.click(screen.getByRole("button", { name: x.phenoCompute }));
  await screen.findByText("PhenoAge: 41.123456789 years");
  expect(screen.getByText("Mortality score: 0.0123")).toBeInTheDocument();
  expect(screen.getByText("Linear predictor (xb): -5.5")).toBeInTheDocument();
  expect(screen.getByText("albumin_g_per_l: result 1, 45.25 g/L (converted)")).toBeInTheDocument();
  expect(setItem).not.toHaveBeenCalled();
  expect(document.cookie).not.toContain("42.5");
});

test("IT and ZH have words for every refusal code", () => {
  const codes = Object.keys(x.phenoReasons);
  for (const locale of ["it", "zh"] as const) {
    expect(Object.keys(labExportStrings[locale].phenoReasons)).toEqual(codes);
  }
});

test("the report page has no axe violations with the exports and PhenoAge sections", async () => {
  await askPheno("42");
  await screen.findByText(x.phenoReasons.analyte_not_mapped);
  await waitFor(() => expect(screen.queryByText(t.rangesLoading)).toBeNull());
  const res = await axe.run(document.body, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    rules: { "color-contrast": { enabled: false } },
  });
  expect(res.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
});

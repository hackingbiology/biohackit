// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { expect, test } from "@jest/globals";
import { readFileSync } from "fs";
import { join } from "path";
import { dashboardStrings, type Locale } from "@/lib/i18n";

interface Property {
  enum?: unknown[];
  const?: unknown;
}

interface Schema {
  properties?: Record<string, Property>;
}

const contract = JSON.parse(
  readFileSync(join(__dirname, "../../../openspec/contracts/m09/api.json"), "utf8"),
) as { components: { schemas: Record<string, Schema> } };
const schemas = contract.components.schemas;

function valuesOf(property: Property | undefined): string[] {
  if (!property) return [];
  const values: string[] = [];
  if (typeof property.const === "string") values.push(property.const);
  for (const value of property.enum ?? []) {
    if (typeof value === "string") values.push(value);
  }
  return values;
}

function codesIn(propertyNames: string[]): string[] {
  return Object.values(schemas).flatMap((schema) =>
    propertyNames.flatMap((name) => valuesOf(schema.properties?.[name])),
  );
}

function codeField(schema: string, property: string): string[] {
  return valuesOf(schemas[schema]?.properties?.[property]);
}

const DESIGN_REASONS = [
  "no_results",
  "no_dated_result",
  "no_value_in_analyte_unit",
  "all_results_excluded",
  "no_clock_reading",
  "inputs_undated",
  "no_uncertainty_source",
  "analyte_not_mapped",
  "missing_input",
  "not_finite_input",
  "ambiguous_analyte",
  "unit_not_convertible",
  "crp_not_positive",
  "mortality_score_out_of_range",
  "no_groups_defined",
];

const CODES = new Set<string>([
  ...codesIn(["status", "reason", "groups_reason"]),
  ...codeField("Action", "code"),
  ...codeField("Signal", "code"),
  ...codeField("LaterPart", "code"),
  ...codeField("SheetRefused", "code"),
  ...codeField("SheetLimit", "code"),
  ...codeField("AttentionItem", "kind"),
  ...DESIGN_REASONS,
]);

// scenario: dashboards-and-doctor-view::every-code-has-a-sentence
test("every status, reason, signal and quick-action code of the contract has an English sentence", () => {
  expect(CODES.size).toBeGreaterThan(40);
  const missing = [...CODES].filter((code) => {
    const sentence = dashboardStrings.en.code[code];
    return typeof sentence !== "string" || sentence.trim() === "";
  });
  expect(missing).toEqual([]);
  expect(CODES.has("critical_value")).toBe(true);
  expect(CODES.has("module_not_available")).toBe(true);
  expect(CODES.has("prepare_for_doctor")).toBe(true);
});

test("every English code sentence exists in Italian and Chinese", () => {
  const en = dashboardStrings.en.code;
  for (const locale of ["it", "zh"] as Locale[]) {
    const other = dashboardStrings[locale].code;
    expect(Object.keys(other).sort()).toEqual(Object.keys(en).sort());
    for (const [code, sentence] of Object.entries(en)) {
      expect(other[code].trim()).not.toBe("");
      expect(other[code]).not.toBe(sentence);
    }
  }
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// The draft form as plain data: what the page shows, the request body it sends, and the
// checks done before any request. Nothing here converts, looks up or computes a value:
// amount, unit and LOINC code go out exactly as typed (docs/api-protocols.md).

import type { Protocol } from "@/lib/protocols";

/** The closed values of docs/api-protocols.md. */
export const ROUTES = [
  "oral",
  "sublingual",
  "topical",
  "intranasal",
  "inhaled",
  "subcutaneous",
  "intramuscular",
  "other",
] as const;
export const PURPOSES = ["efficacy", "safety", "baseline"] as const;

/** Keys the API reads on an item that the form has no field for; they are carried over unchanged. */
const KEPT = ["product_id", "units_per_day", "genomic"] as const;

export interface InterventionForm {
  name: string;
  amount: string;
  unit: string;
  schedule: string;
  basis: "absolute" | "per_body_weight";
  provenance: "" | "human-derived" | "animal-derived";
  provenance_source: string;
  route: string;
  formulation: string;
  kept: Record<string, unknown>;
}

export interface MeasureForm {
  loinc_code: string;
  purpose: (typeof PURPOSES)[number];
  kept: Record<string, unknown>;
}

export interface CycleForm {
  label: string;
  on_days: string;
  off_days: string;
}

export interface FormState {
  title: string;
  level: "" | "medical" | "research";
  goals: string[];
  interventions: InterventionForm[];
  measures: MeasureForm[];
  cycles: CycleForm[];
}

export const emptyForm = (): FormState => ({
  title: "",
  level: "",
  goals: [],
  interventions: [],
  measures: [],
  cycles: [],
});

export const emptyIntervention = (): InterventionForm => ({
  name: "",
  amount: "",
  unit: "",
  schedule: "",
  basis: "absolute",
  provenance: "",
  provenance_source: "",
  route: "",
  formulation: "",
  kept: {},
});

/** A new draft with one intervention that holds only a name. */
export const formWithName = (name: string): FormState => ({
  ...emptyForm(),
  interventions: [{ ...emptyIntervention(), name }],
});

export const emptyMeasure = (): MeasureForm => ({ loinc_code: "", purpose: "efficacy", kept: {} });
export const emptyCycle = (): CycleForm => ({ label: "", on_days: "", off_days: "" });

function keptOf(item: object): Record<string, unknown> {
  const source = item as Record<string, unknown>;
  const out: Record<string, unknown> = {};
  for (const key of KEPT) {
    const value = source[key];
    if (value !== undefined && value !== null && value !== "") out[key] = value;
  }
  return out;
}

export function formOf(p: Protocol): FormState {
  return {
    title: p.title,
    level: p.level,
    goals: [...p.goals],
    interventions: p.interventions.map((i) => ({
      name: i.name,
      amount: i.amount,
      unit: i.unit,
      schedule: i.schedule,
      basis: i.basis,
      provenance: i.provenance,
      provenance_source: i.provenance_source,
      route: i.route,
      formulation: i.formulation,
      kept: keptOf(i),
    })),
    measures: p.measures.map((m) => ({ loinc_code: m.loinc_code, purpose: m.purpose, kept: keptOf(m) })),
    cycles: p.cycles.map((c) => ({ label: c.label, on_days: String(c.on_days), off_days: String(c.off_days) })),
  };
}

type Body = Record<string, unknown>;

function interventionBody(i: InterventionForm): Body {
  const out: Body = {
    name: i.name.trim(),
    amount: i.amount.trim(),
    unit: i.unit.trim(),
    schedule: i.schedule.trim(),
    basis: i.basis,
    ...i.kept,
  };
  if (i.provenance !== "") {
    out.provenance = i.provenance;
    out.provenance_source = i.provenance_source.trim();
  }
  if (i.route !== "") out.route = i.route;
  if (i.formulation.trim() !== "") out.formulation = i.formulation.trim();
  return out;
}

/** Every field the API accepts, from the form. The days are whole numbers typed by the user. */
export function bodyOf(f: FormState): Body {
  return {
    title: f.title.trim(),
    level: f.level,
    goals: f.goals.map((g) => g.trim()).filter((g) => g !== ""),
    interventions: f.interventions.map(interventionBody),
    measures: f.measures.map((m) => ({ loinc_code: m.loinc_code.trim(), purpose: m.purpose, ...m.kept })),
    cycles: f.cycles.map((c) => ({
      label: c.label.trim(),
      on_days: Number(c.on_days),
      off_days: Number(c.off_days),
    })),
  };
}

/** A create sends only what was filled in: no empty level, no empty lists. */
export function createBody(f: FormState): Body {
  const body = bodyOf(f);
  if (f.level === "") delete body.level;
  for (const key of ["goals", "interventions", "measures", "cycles"]) {
    if ((body[key] as unknown[]).length === 0) delete body[key];
  }
  return body;
}

/** An edit sends only the fields that differ from the saved draft (never a reason). */
export function changesOf(saved: FormState, now: FormState): Body {
  const before = bodyOf(saved);
  const after = bodyOf(now);
  const out: Body = {};
  for (const key of Object.keys(after)) {
    if (JSON.stringify(after[key]) !== JSON.stringify(before[key])) out[key] = after[key];
  }
  // The API refuses an empty level (services.py _choice); a saved level cannot be cleared.
  if (out.level === "") delete out.level;
  return out;
}

export interface Problem {
  code: "title" | "name" | "source" | "provenance" | "loinc" | "cycleLabel" | "days";
  /** Id of the field to focus. */
  field: string;
}

const WHOLE = /^\d+$/;

/** The first thing wrong in the form, or null when it can be sent. */
export function problemOf(f: FormState): Problem | null {
  if (f.title.trim() === "") return { code: "title", field: "pb-title" };
  for (const [n, i] of f.interventions.entries()) {
    if (i.name.trim() === "") return { code: "name", field: `pb-iv-${n}-name` };
    if (i.provenance !== "" && i.provenance_source.trim() === "") {
      return { code: "source", field: `pb-iv-${n}-source` };
    }
    if (i.provenance === "" && i.provenance_source.trim() !== "") {
      return { code: "provenance", field: `pb-iv-${n}-provenance` };
    }
  }
  for (const [n, m] of f.measures.entries()) {
    if (m.loinc_code.trim() === "") return { code: "loinc", field: `pb-ms-${n}-code` };
  }
  for (const [n, c] of f.cycles.entries()) {
    if (c.label.trim() === "") return { code: "cycleLabel", field: `pb-cy-${n}-label` };
    if (!WHOLE.test(c.on_days.trim())) return { code: "days", field: `pb-cy-${n}-on` };
    if (!WHOLE.test(c.off_days.trim())) return { code: "days", field: `pb-cy-${n}-off` };
  }
  return null;
}

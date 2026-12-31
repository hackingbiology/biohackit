// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// The draft form as plain data: what the page shows, the request body it sends, and the
// checks done before any request. Nothing here converts, looks up or computes a value:
// amount, unit and LOINC code go out exactly as typed (docs/api-protocols.md).

import { MODES, type Cadence, type Mode } from "@/lib/exercise";
import type { Intervention, Phase, Protocol } from "@/lib/protocols";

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
export const PHASES = ["initiation", "titration", "maintenance"] as const satisfies readonly Phase[];

/** When an intervention is taken: nothing declared, a typed schedule by its mode, or only when needed. */
export type When = "" | Mode | "as_needed";
export const WHENS: readonly When[] = ["", ...MODES, "as_needed"];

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
  when: When;
  /** Used with a typed schedule only; as typed. */
  times: string;
  /** ISO weekdays, 1 is Monday; used with `days_of_week` only. */
  days: number[];
  /** Used with `interval` only; as typed. */
  every: string;
  /** YYYY-MM-DD. Asked for with `interval`; one stored with another schedule is kept until the choice changes. */
  first_day: string;
  /** The id of a catalog substance, "" when not linked. */
  substance_id: string;
  phase: "" | Phase;
  kept: Record<string, unknown>;
}

export interface MeasureForm {
  loinc_code: string;
  purpose: (typeof PURPOSES)[number];
  /** Days between two tests, as typed; "" when not given. */
  repeat: string;
  optional: boolean;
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

type Schedule = Pick<InterventionForm, "when" | "times" | "days" | "every" | "first_day">;

/** Once a day is what the API stores when a schedule says nothing else. */
const NO_SCHEDULE: Schedule = { when: "", times: "1", days: [], every: "", first_day: "" };

const isTyped = (when: When): when is Mode => when !== "" && when !== "as_needed";

/** Another choice of "when": what no longer applies is removed; the times a day stay between typed schedules. */
export function scheduleFor(when: When, before: Schedule): Schedule {
  const times = isTyped(when) && isTyped(before.when) ? before.times : NO_SCHEDULE.times;
  return { ...NO_SCHEDULE, when, times };
}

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
  ...NO_SCHEDULE,
  substance_id: "",
  phase: "",
  kept: {},
});

/** A new draft with one intervention that holds only a name. */
export const formWithName = (name: string): FormState => ({
  ...emptyForm(),
  interventions: [{ ...emptyIntervention(), name }],
});

export const emptyMeasure = (): MeasureForm => ({ loinc_code: "", purpose: "efficacy", repeat: "", optional: false, kept: {} });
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

function scheduleOf(i: Intervention): Schedule {
  if (!i.cadence) return { ...NO_SCHEDULE, when: i.as_needed ? "as_needed" : "" };
  return {
    when: i.cadence.mode,
    times: String(i.cadence.times_per_day),
    days: i.cadence.days_of_week ?? [],
    every: String(i.cadence.interval_days ?? ""),
    first_day: i.cadence_start ?? "",
  };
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
      ...scheduleOf(i),
      substance_id: String(i.substance_id ?? ""),
      phase: i.phase ?? "",
      kept: keptOf(i),
    })),
    measures: p.measures.map((m) => ({
      loinc_code: m.loinc_code,
      purpose: m.purpose,
      repeat: String(m.interval_days ?? ""),
      optional: m.optional ?? false,
      kept: keptOf(m),
    })),
    cycles: p.cycles.map((c) => ({ label: c.label, on_days: String(c.on_days), off_days: String(c.off_days) })),
  };
}

type Body = Record<string, unknown>;

const WHOLE = /^\d+$/;

/** A whole number goes out as a number; any other text as typed, so the API refuses it in words. */
const numberOrText = (text: string): number | string => (WHOLE.test(text.trim()) ? Number(text) : text.trim());

/** The planning keys that are set (docs/api-protocols.md); the free-text schedule plays no part. */
function planningBody(i: InterventionForm): Body {
  const out: Body = {};
  if (isTyped(i.when)) {
    const cadence: Cadence = {
      mode: i.when,
      times_per_day: numberOrText(i.times),
      days_of_week: i.when === "days_of_week" ? i.days : null,
      interval_days: i.when === "interval" ? numberOrText(i.every) : null,
    };
    out.cadence = cadence;
    if (i.first_day !== "") out.cadence_start = i.first_day;
  }
  if (i.when === "as_needed") out.as_needed = true;
  if (i.substance_id !== "") out.substance_id = Number(i.substance_id);
  if (i.phase !== "") out.phase = i.phase;
  return out;
}

function measureBody(m: MeasureForm): Body {
  const out: Body = { loinc_code: m.loinc_code.trim(), purpose: m.purpose, ...m.kept };
  if (m.repeat.trim() !== "") out.interval_days = numberOrText(m.repeat);
  if (m.optional) out.optional = true;
  return out;
}

function interventionBody(i: InterventionForm): Body {
  const out: Body = {
    name: i.name.trim(),
    amount: i.amount.trim(),
    unit: i.unit.trim(),
    schedule: i.schedule.trim(),
    basis: i.basis,
    ...i.kept,
    ...planningBody(i),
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
    measures: f.measures.map(measureBody),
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

/** Problems whose words stand beside their field (M05 design 6.1); the others are said above the save button. */
const INLINE = ["firstDay", "weekday", "interval"] as const;
type InlineCode = (typeof INLINE)[number];

export interface Problem {
  code: "title" | "name" | "source" | "provenance" | "loinc" | "cycleLabel" | "days" | InlineCode;
  /** Id of the field to focus. */
  field: string;
}

export const isInline = (p: Problem): boolean => (INLINE as readonly string[]).includes(p.code);

/** The limits of docs/api-protocols.md, for a schedule and for a test. */
const isInterval = (text: string): boolean => WHOLE.test(text.trim()) && Number(text) >= 1 && Number(text) <= 366;

function scheduleProblem(i: InterventionForm, n: number, needsFirstDay: boolean): Problem | null {
  if (i.when === "days_of_week" && i.days.length === 0) return { code: "weekday", field: `pb-iv-${n}-day-1` };
  if (i.when !== "interval") return null;
  if (!isInterval(i.every)) return { code: "interval", field: `pb-iv-${n}-every` };
  if (needsFirstDay && i.first_day === "") return { code: "firstDay", field: `pb-iv-${n}-first-day` };
  return null;
}

/**
 * The first thing wrong in the form, or null when it can be sent. `needsFirstDay`: a draft may lack
 * the first day of an interval, a version may not (M05 design 2).
 */
export function problemOf(f: FormState, needsFirstDay: boolean): Problem | null {
  if (f.title.trim() === "") return { code: "title", field: "pb-title" };
  for (const [n, i] of f.interventions.entries()) {
    if (i.name.trim() === "") return { code: "name", field: `pb-iv-${n}-name` };
    if (i.provenance !== "" && i.provenance_source.trim() === "") {
      return { code: "source", field: `pb-iv-${n}-source` };
    }
    if (i.provenance === "" && i.provenance_source.trim() !== "") {
      return { code: "provenance", field: `pb-iv-${n}-provenance` };
    }
    const schedule = scheduleProblem(i, n, needsFirstDay);
    if (schedule) return schedule;
  }
  for (const [n, m] of f.measures.entries()) {
    if (m.loinc_code.trim() === "") return { code: "loinc", field: `pb-ms-${n}-code` };
    if (m.repeat.trim() !== "" && !isInterval(m.repeat)) return { code: "interval", field: `pb-ms-${n}-repeat` };
  }
  for (const [n, c] of f.cycles.entries()) {
    if (c.label.trim() === "") return { code: "cycleLabel", field: `pb-cy-${n}-label` };
    if (!WHOLE.test(c.on_days.trim())) return { code: "days", field: `pb-cy-${n}-on` };
    if (!WHOLE.test(c.off_days.trim())) return { code: "days", field: `pb-cy-${n}-off` };
  }
  return null;
}

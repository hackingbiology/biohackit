// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// Client for the plan and its setting (openspec/contracts/m05/api.json). The days and the dates come from the API.
// A code is typed as a string: one that the page does not know is shown as not understood, never hidden.

import { callOwner } from "@/lib/nutrition";
import { fetchProtocols, get, isObject, type Protocol } from "@/lib/protocols";

export const TYPES = ["safety", "efficacy", "baseline", "optional"] as const;
/** In the order of the filter (design 6.6). */
export const STATUSES = [
  "overdue", "to_do_now", "late", "due", "coming_up", "planned", "paused", "no_date", "done",
] as const;

export interface Analyte {
  loinc_code: string;
  name: string;
}

export interface Substance {
  id: number;
  name: string;
}

export interface InterventionRef {
  protocol_id: number;
  position: number;
  name: string;
}

export interface AppliesTo {
  age_min_years: number | null;
  age_max_years: number | null;
  sex: string | null;
}

export interface Source {
  name: string;
  version: string | null;
  licence: string;
  url: string;
  retrieved_on: string;
}

export interface Review {
  tool: string;
  reviewed_on: string;
  verdict: string;
  text: string;
  resolved_by: string | null;
  resolved_on: string | null;
}

/** What a stored rule and a stored preparation have in common. */
export interface Cited {
  quote: string;
  origin: string;
  origin_tool: string | null;
  source: Source;
  review: Review;
}

/** The three areas that are always named, also when one has no rule (Q4173). */
export const REFERENCE_AREAS = ["us", "eu", "cn"] as const;

export interface Rule extends Cited {
  id: number;
  /** One of `Area` in the contract. */
  area: string;
  reason: string;
  applies_to: AppliesTo;
}

export interface Requirement extends Cited {
  kind: string;
  window_start: string | null;
  window_end: string | null;
  substance: Substance | null;
  text: string;
}

export interface LastResult {
  date: string;
  validation_state: string;
  flag: string | null;
  report: number;
}

export interface Gap {
  code: string;
  interventions: InterventionRef[];
  substance: Substance | null;
  as_ingredient: boolean;
  analyte: Analyte | null;
  reason: string | null;
  loinc_code: string | null;
  profile_field: string | null;
  review_text: string | null;
  applies_to: AppliesTo | null;
  area: string | null;
  result: LastResult | null;
}

export interface Reason {
  code: string;
  type: string;
  protocol: { id: number; title: string } | null;
  measure_position: number | null;
  intervention: InterventionRef | null;
  phase: string | null;
  substance: Substance | null;
  as_ingredient: boolean;
  rule: Rule | null;
  optional: boolean;
  interval_days: number | null;
  gives_interval: boolean;
  start: string;
  status: string;
  due_on: string | null;
  days_overdue: number;
  days_active: number | null;
}

export interface Item {
  analyte: Analyte;
  types: string[];
  status: string;
  due_on: string | null;
  days_overdue: number;
  /** Never empty; the first one gives the status of the test. */
  reasons: Reason[];
  last_result: LastResult | null;
  requirements: Requirement[];
  projected_dates: { date: string; type: string; reason: string }[];
}

export interface Plan {
  as_of: string;
  gaps: Gap[];
  items: Item[];
}

export type Problem = "signIn" | "tooMany" | "error";

export type PlanOutcome =
  /** `protocols` is read only when the plan holds no test, to say why (Q3651). */
  | { kind: "ok"; plan: Plan; protocols: Protocol[] }
  | { kind: Problem };

const isPlan = (body: unknown): boolean => {
  if (!isObject(body)) return false;
  const plan = body as Plan;
  return typeof plan.as_of === "string" && Array.isArray(plan.gaps) && Array.isArray(plan.items);
};

const problemOf = (status: number): { kind: Problem } => ({
  kind: status === 401 ? "signIn" : status === 429 ? "tooMany" : "error",
});

/** Any answer that is not a plan is a problem, never an empty plan. Rejects when the server is not reached. */
export async function fetchPlan(): Promise<PlanOutcome> {
  const { status, data: plan } = await get<Plan>("/api/planner/plan/", isPlan);
  if (!plan) return problemOf(status);
  if (plan.items.length > 0) return { kind: "ok", plan, protocols: [] };
  const list = await fetchProtocols();
  return list.data ? { kind: "ok", plan, protocols: list.data } : problemOf(list.status);
}

/** `days` null: the person has chosen nothing (Q3647). `invalid`: the server refused the number. */
export type SettingOutcome = { kind: "ok"; days: number | null } | { kind: Problem | "invalid" };

interface Setting {
  window_days: number | null;
}

const isSetting = (body: unknown): boolean => {
  if (!isObject(body)) return false;
  const { window_days: days } = body as Setting;
  return days === null || Number.isInteger(days);
};

async function askSetting(method: "GET" | "PUT", payload?: Setting): Promise<SettingOutcome> {
  // The message of a 400 is for developers: the page has its own words.
  const { status, data } = await callOwner<Setting>("/api/planner", () => "", method, "/setting/", isSetting, payload);
  if (data) return { kind: "ok", days: data.window_days };
  return status === 400 ? { kind: "invalid" } : problemOf(status);
}

/** Both reject when the server is not reached. */
export const fetchSetting = () => askSetting("GET");
export const saveSetting = (days: number) => askSetting("PUT", { window_days: days });

const MAX_WINDOW_DAYS = 366;

/** The typed days, or null when the text is not a whole number from 0 to 366. */
export function daysTyped(text: string): number | null {
  const days = /^[0-9]+$/.test(text.trim()) ? Number(text) : NaN;
  return days <= MAX_WINDOW_DAYS ? days : null;
}

/** Calendar days from one YYYY-MM-DD to another. */
export const daysBetween = (from: string, to: string): number => (Date.parse(to) - Date.parse(from)) / 86_400_000;

/** The address of a source, only when it is a web address. */
export function webAddress(url: string): string | undefined {
  return /^https?:\/\//i.test(url) ? url : undefined;
}

const ON_TIME = ["coming_up", "planned", "paused", "no_date", "done"];

/** Design 6.6: never with a gap, and never with a status that the page does not know. */
export function isAllOnTime({ gaps, items }: Plan): boolean {
  return gaps.length === 0 && items.length > 0 && items.every((item) => ON_TIME.includes(item.status));
}

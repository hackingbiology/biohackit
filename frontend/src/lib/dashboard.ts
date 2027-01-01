// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client and types for the M09 dashboard endpoints (openspec/contracts/m09/api.json).
// Every decimal is text, as the API sends it. Nothing is computed here.

import { isObject, type Fetched } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Status = "ok" | "not_determinable" | "unavailable";

export interface Source {
  name: string;
  version: string;
  url: string;
  retrieved_at: string;
}

export interface RangeFound {
  /** `threshold_one_side_only` and `unchecked_side`: safety threshold only. */
  status: "inside" | "above" | "below" | "threshold_one_side_only" | "not_comparable";
  low: string | null;
  high: string | null;
  unit: string;
  source: Source;
  unchecked_side?: "low" | "high" | null;
}

export interface RangeAbsent {
  status: "none";
  reason:
    | "no_range"
    | "no_reference_range"
    | "no_range_for_person"
    | "range_contested"
    | "no_safety_threshold"
    | "threshold_contested"
    | "ambiguous_several_thresholds"
    | "no_birth_date"
    | "no_sex";
}

export type RangeStatus = RangeFound | RangeAbsent;

export interface Ranges {
  laboratory: RangeStatus;
  optimal: RangeStatus;
  safety: RangeStatus;
}

export interface Result {
  id: number;
  report: number;
  loinc_code: string;
  date: string | null;
  date_basis: "collected" | "reported" | null;
  value: string | null;
  unit: string;
  reported_value: string;
  reported_unit: string;
  laboratory: string | null;
  method: string | null;
  state: "entered" | "user_confirmed" | "source_verified" | "disputed" | "retracted";
  not_used: "retracted" | "disputed" | "no_dated_result" | "no_value_in_analyte_unit" | null;
}

export interface Change {
  laboratory: boolean;
  method: boolean;
}

export interface Point {
  result: Result;
  age: number | null;
  ranges: Ranges;
  change: Change | null;
  active: string[];
}

export interface ProtocolRef {
  id: number;
  title: string;
}

export interface Span {
  id: string;
  kind: "intervention" | "therapy";
  name: string;
  amount: string;
  unit: string;
  basis: "absolute" | "per_body_weight";
  protocol: ProtocolRef | null;
  version: number | null;
  start: string;
  start_declared: boolean;
  end: string | null;
}

export interface TrendResult {
  raised: boolean;
  slope: string | null;
  slope_unit: "analyte_unit_per_365_days" | "fraction_of_mean_per_365_days" | null;
  r_squared: string | null;
  standard_error: string | null;
  jump: string | null;
  jump_basis: "analyte_unit" | "fraction_of_previous_value" | null;
  source: Source;
}

export interface Trend {
  status: "ok" | "not_determinable";
  reason: "no_rule" | "insufficient_points" | "insufficient_span" | null;
  points: number;
  points_needed: number;
  days: number | null;
  days_needed: number | null;
  result: TrendResult | null;
}

export interface Signal {
  code: "critical_value" | "sustained_trend" | "sudden_jump";
  direction: "above" | "below";
  source: Source;
}

export interface Reason {
  purpose: "efficacy" | "safety" | "baseline";
  protocol: ProtocolRef;
}

export interface Marker {
  person: string;
  as_of: string;
  loinc_code: string;
  name: string;
  unit: string;
  status: Status;
  reason: string | null;
  points: Point[];
  not_used: Result[];
  spans: Span[];
  trend: Trend;
  signals: Signal[];
  reasons: Reason[];
}

export interface AttentionItem {
  kind:
    | "critical_value"
    | "overdue"
    | "to_do_now"
    | "off_track"
    | "sustained_trend"
    | "sudden_jump";
  loinc_code: string | null;
  name: string | null;
  protocol: ProtocolRef | null;
  substance: string | null;
  origin: "safety_rule" | "safety_core" | "declared" | "own_marks" | "stored_reference" | null;
  active_days: number | null;
  overdue_days: number | null;
  value: string | null;
  unit: string | null;
  direction: "above" | "below" | null;
  percent: number | null;
  trend: TrendResult | null;
  source: Source | null;
}

export interface Attention {
  items: AttentionItem[];
  plan_status: "ok" | "unavailable";
  plan_gaps: number | null;
}

export interface AgeDelta {
  delta_years: string;
  half_width_years: string;
  meaning: string;
  clock: string;
  laboratory: string | null;
  date: string;
  source: Source;
}

export interface Coverage {
  groups_with_results: number;
  groups: number;
  newest: string | null;
  newest_days: number | null;
}

export interface Headline {
  kind: "age_delta" | "coverage";
  age_delta: AgeDelta | null;
  coverage: Coverage;
  reason: string | null;
  missing: string[];
}

export type ActionCode =
  | "add_lab_report"
  | "import_csv"
  | "describe_protocol"
  | "mark_today"
  | "confirm_results"
  | "prepare_for_doctor";

export interface Action {
  code: ActionCode;
  count: number | null;
}

export interface Adherence {
  status: "ok" | "unavailable";
  reason: "module_not_available" | null;
  first: string | null;
  last: string | null;
  due: number | null;
  marked: number | null;
  not_marked: number | null;
  percent: number | null;
  band: "green" | "orange" | "red" | "too_few_marks" | null;
}

export interface ProtocolLine {
  id: number;
  title: string;
  level: "" | "medical" | "research";
  state: "draft" | "active" | "paused";
  active_since: string | null;
  paused_since: string | null;
  adherence: Adherence | null;
}

export interface SafetyMarker {
  measured: boolean;
  days_since: number | null;
  protocol: ProtocolRef;
  active_since: string | null;
}

export interface Tile {
  loinc_code: string;
  name: string;
  unit: string;
  status: Status;
  reason: string | null;
  latest: Result | null;
  previous: Result | null;
  change: Change | null;
  ranges: Ranges | null;
  reasons: Reason[];
  safety: SafetyMarker | null;
  signals: Signal[];
}

export interface Group {
  kind: "stored" | "ungrouped";
  name: string | null;
  source: Source | null;
  expected: number | null;
  present: number;
  newest: string | null;
  newest_days: number | null;
  tiles: Tile[];
}

export interface LaterPart {
  code: "cohort" | "percentile" | "evidence";
  status: "unavailable";
  reason: "module_not_available";
}

export interface ClockInput {
  role: string;
  loinc_code: string;
  result: number;
  value: string;
  unit: string;
}

export interface ClockReading {
  clock: string;
  constants_version: string;
  laboratory: string | null;
  date: string;
  years: string;
  age: number | null;
  age_delta: AgeDelta | null;
  reason: string | null;
  inputs: ClockInput[];
}

export interface Clocks {
  person: string;
  status: Status;
  reason: string | null;
  missing: string[];
  readings: ClockReading[];
}

export interface Dashboard {
  person: string;
  as_of: string;
  attention: Attention;
  headline: Headline;
  actions: Action[];
  protocols: ProtocolLine[];
  groups_status: Status;
  groups_reason: "no_groups_defined" | null;
  groups: Group[];
  clocks: ClockReading[];
  later: LaterPart[];
}

async function get<T>(
  path: string,
  credentials: "include" | "omit",
): Promise<Fetched<T>> {
  const res = await fetch(`${API_URL}${path}`, {
    method: "GET",
    credentials,
    headers: { Accept: "application/json" },
  });
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  const ok = res.status === 200 && isObject(body);
  return { status: res.status, data: ok ? (body as T) : null, detail: "" };
}

export function fetchDashboard(): Promise<Fetched<Dashboard>> {
  return get("/api/dashboard/", "include");
}

export function fetchMarker(loincCode: string): Promise<Fetched<Marker>> {
  return get(`/api/dashboard/biomarkers/${encodeURIComponent(loincCode)}/`, "include");
}

export function fetchClocks(): Promise<Fetched<Clocks>> {
  return get("/api/dashboard/clocks/", "include");
}

export function fetchPublicDashboard(displayName: string): Promise<Fetched<Dashboard>> {
  return get(`/api/public/people/${encodeURIComponent(displayName)}/dashboard/`, "omit");
}

export function fetchPublicMarker(
  displayName: string,
  loincCode: string,
): Promise<Fetched<Marker>> {
  return get(
    `/api/public/people/${encodeURIComponent(displayName)}/biomarkers/${encodeURIComponent(loincCode)}/`,
    "omit",
  );
}

export function fetchPublicClocks(displayName: string): Promise<Fetched<Clocks>> {
  return get(`/api/public/people/${encodeURIComponent(displayName)}/clocks/`, "omit");
}

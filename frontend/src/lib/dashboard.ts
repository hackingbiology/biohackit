// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Types of the M09 contract (openspec/contracts/m09/api.json). Every decimal is
// text, as the API sends it.

export interface Source {
  name: string;
  version: string;
  url: string;
  retrieved_at: string;
}

export interface RangeFound {
  status: "inside" | "above" | "below" | "not_comparable";
  low: string | null;
  high: string | null;
  unit: string;
  source: Source;
}

export interface RangeAbsent {
  status: "none";
  reason: "no_range" | "ambiguous_several_thresholds" | "no_birth_date" | "no_sex";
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
  status: "ok" | "not_determinable" | "unavailable";
  reason: string | null;
  points: Point[];
  not_used: Result[];
  spans: Span[];
  trend: Trend;
  signals: Signal[];
  reasons: Reason[];
}

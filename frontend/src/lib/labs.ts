// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the lab API documented in docs/api-labs.md (CSV import part).
// The browser session cookie plus the X-CSRFToken header authenticate it.

import { csrfToken } from "@/lib/allauth";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type RowStatus = "recognised" | "not_recognised" | "inferred";

export interface RangeSource {
  name: string;
  version: string;
  licence: string;
  url: string;
  retrieved_at: string;
}

export interface Plausibility {
  status: "within" | "outside" | "not_checked";
  range_source: RangeSource | null;
}

export interface PreviewRow {
  row: number;
  status: RowStatus;
  reason: string;
  loinc_code: string;
  value: string | number | null;
  unit: string;
  plausibility: Plausibility | null;
}

export interface PreviewResult {
  status: number;
  rows: PreviewRow[];
  detail: string;
}

export interface ConfirmedReport {
  id: number;
  original_retained: boolean;
}

export interface ConfirmResult {
  status: number;
  rows: PreviewRow[];
  detail: string;
  report: ConfirmedReport | null;
}

export interface RollbackResult {
  status: number;
  detail: string;
}

async function readJson(res: Response): Promise<Record<string, unknown>> {
  try {
    const body: unknown = await res.json();
    return typeof body === "object" && body !== null
      ? (body as Record<string, unknown>)
      : {};
  } catch {
    return {};
  }
}

function request(
  method: "GET" | "POST" | "DELETE" | "PATCH",
  path: string,
  body?: FormData | string,
): Promise<Response> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-CSRFToken": csrfToken(),
  };
  if (typeof body === "string") headers["Content-Type"] = "application/json";
  return fetch(`${API_URL}${path}`, {
    method,
    credentials: "include",
    headers,
    body,
  });
}

function rowsOf(body: Record<string, unknown>): PreviewRow[] {
  return Array.isArray(body.rows) ? (body.rows as PreviewRow[]) : [];
}

function detailOf(body: Record<string, unknown>): string {
  if (typeof body.detail === "string") return body.detail;
  for (const value of Object.values(body)) {
    if (typeof value === "string") return value;
    if (Array.isArray(value) && typeof value[0] === "string") return value[0];
  }
  return "";
}

export async function previewCsv(
  file: File,
  redactTerms?: string[],
): Promise<PreviewResult> {
  const form = new FormData();
  form.append("file", file);
  for (const term of redactTerms ?? []) form.append("redact_terms", term);
  const res = await request("POST", "/api/labs/imports/csv/preview/", form);
  const body = await readJson(res);
  return { status: res.status, rows: rowsOf(body), detail: detailOf(body) };
}

export async function confirmCsv(
  file: File,
  laboratory?: string,
): Promise<ConfirmResult> {
  const form = new FormData();
  form.append("file", file);
  if (laboratory) form.append("laboratory", laboratory);
  const res = await request("POST", "/api/labs/imports/csv/confirm/", form);
  const body = await readJson(res);
  const report =
    res.status === 201 && typeof body.id === "number"
      ? { id: body.id, original_retained: body.original_retained === true }
      : null;
  return {
    status: res.status,
    rows: rowsOf(body),
    detail: detailOf(body),
    report,
  };
}

export interface GetbasedFlag {
  code: string;
  text: string;
  model_id?: string;
  provider?: string;
  qualifier?: string;
}

export interface GetbasedRow {
  marker: string;
  value: string | null;
  date: string | null;
  status: "matched" | "not_recognised" | "not_imported";
  reason: string;
  loinc_code: string | null;
  unit: string | null;
  mapping_source: string | null;
  flags: GetbasedFlag[];
}

export interface GetbasedSummary {
  total: number;
  matched: number;
  not_recognised: number;
  left_out: number;
  left_out_deleted: number;
  left_out_calculated: number;
}

export type GetbasedPreviewOutcome =
  | { kind: "choose_profile"; profileIds: string[]; detail: string }
  | {
      kind: "preview";
      rows: GetbasedRow[];
      summary: GetbasedSummary;
      canConfirm: boolean;
    }
  | { kind: "error"; status: number; detail: string };

export type GetbasedConfirmOutcome =
  | {
      kind: "stored";
      reportId: number;
      storedCount: number;
      leftOutCalculated: number;
      leftOutDeleted: number;
    }
  | { kind: "refused"; rows: GetbasedRow[]; detail: string }
  | { kind: "error"; status: number; detail: string };

function getbasedForm(file: File, profileId?: string): FormData {
  const form = new FormData();
  form.append("file", file);
  if (profileId) form.append("profile_id", profileId);
  return form;
}

function numberOf(value: unknown): number {
  return typeof value === "number" ? value : 0;
}

export async function previewGetbased(
  file: File,
  profileId?: string,
): Promise<GetbasedPreviewOutcome> {
  const res = await request(
    "POST",
    "/api/labs/imports/getbased/preview/",
    getbasedForm(file, profileId),
  );
  const body = await readJson(res);
  if (res.status !== 200) {
    return { kind: "error", status: res.status, detail: detailOf(body) };
  }
  if (body.status === "choose_profile" && Array.isArray(body.profile_ids)) {
    return {
      kind: "choose_profile",
      profileIds: body.profile_ids.filter(
        (id): id is string => typeof id === "string",
      ),
      detail: detailOf(body),
    };
  }
  const summary = (body.summary ?? {}) as Partial<GetbasedSummary>;
  return {
    kind: "preview",
    rows: Array.isArray(body.rows) ? (body.rows as GetbasedRow[]) : [],
    summary: {
      total: numberOf(summary.total),
      matched: numberOf(summary.matched),
      not_recognised: numberOf(summary.not_recognised),
      left_out: numberOf(summary.left_out),
      left_out_deleted: numberOf(summary.left_out_deleted),
      left_out_calculated: numberOf(summary.left_out_calculated),
    },
    canConfirm: body.can_confirm === true,
  };
}

export async function confirmGetbased(
  file: File,
  profileId?: string,
): Promise<GetbasedConfirmOutcome> {
  const res = await request(
    "POST",
    "/api/labs/imports/getbased/confirm/",
    getbasedForm(file, profileId),
  );
  const body = await readJson(res);
  if (res.status === 201 && typeof body.report_id === "number") {
    const left = (body.left_out ?? {}) as Record<string, unknown>;
    return {
      kind: "stored",
      reportId: body.report_id,
      storedCount: numberOf(body.stored_count),
      leftOutCalculated: numberOf(left.calculated),
      leftOutDeleted: numberOf(left.deleted),
    };
  }
  if (res.status === 400 && Array.isArray(body.rows)) {
    return {
      kind: "refused",
      rows: body.rows as GetbasedRow[],
      detail: detailOf(body),
    };
  }
  return { kind: "error", status: res.status, detail: detailOf(body) };
}

/** DELETE answers 204 with no body when the import is rolled back. */
export async function rollbackReport(id: number): Promise<RollbackResult> {
  const res = await request("DELETE", `/api/labs/reports/${id}/`);
  const body = await readJson(res);
  return { status: res.status, detail: detailOf(body) };
}

/** One typed result. reported_value is a string and is sent unchanged. */
export interface ManualResultInput {
  loinc_code: string;
  reported_value: string;
  reported_unit: string;
  laboratory?: string;
  method?: string;
  device?: string;
  collected_at?: string;
  reported_at?: string;
}

/** Field messages by result index; index -1 holds messages about the list itself. */
export type FieldErrors = Record<number, Record<string, string[]>>;

export interface CreateResult {
  status: number;
  id: number | null;
  errors: FieldErrors;
  /** Messages about report-level fields such as laboratory. */
  reportErrors: Record<string, string[]>;
  detail: string;
}

function messages(value: unknown): string[] {
  if (typeof value === "string") return [value];
  return Array.isArray(value)
    ? value.filter((m): m is string => typeof m === "string")
    : [];
}

/** Reads {results: {<index>: {<field>: [msg]}}} or {results: [msg]}. */
function fieldErrorsOf(body: Record<string, unknown>): FieldErrors {
  const out: FieldErrors = {};
  const results = body.results;
  if (Array.isArray(results)) {
    const list = messages(results);
    if (list.length > 0) out[-1] = { results: list };
  } else if (typeof results === "object" && results !== null) {
    for (const [index, fields] of Object.entries(results)) {
      if (typeof fields !== "object" || fields === null) continue;
      const byField: Record<string, string[]> = {};
      for (const [field, msg] of Object.entries(fields)) {
        byField[field] = messages(msg);
      }
      out[Number(index)] = byField;
    }
  }
  return out;
}

/** Reads the report-level keys of a 400 body (everything except results). */
function reportErrorsOf(body: Record<string, unknown>): Record<string, string[]> {
  const out: Record<string, string[]> = {};
  for (const [key, value] of Object.entries(body)) {
    if (key === "results") continue;
    const list = messages(value);
    if (list.length > 0) out[key] = list;
  }
  return out;
}

export async function createReport(
  laboratory: string,
  results: ManualResultInput[],
): Promise<CreateResult> {
  const payload = laboratory ? { laboratory, results } : { results };
  const res = await request(
    "POST",
    "/api/labs/reports/",
    JSON.stringify(payload),
  );
  const body = await readJson(res);
  return {
    status: res.status,
    id: res.status === 201 && typeof body.id === "number" ? body.id : null,
    errors: res.status === 400 ? fieldErrorsOf(body) : {},
    reportErrors: res.status === 400 ? reportErrorsOf(body) : {},
    detail: detailOf(body),
  };
}

export interface ReportResult {
  id: number;
  loinc_code: string;
  laboratory: string;
  method: string;
  device: string;
  collected_at: string | null;
  reported_at: string | null;
  reported_value: string;
  reported_unit: string;
  normalised_value: string | null;
  normalised_unit: string;
  validation_state: string;
  aggregation_eligible: boolean;
  plausibility: Plausibility | null;
}

export interface StoredReport {
  id: number;
  origin: string;
  laboratory: string;
  original_retained: boolean;
  results: ReportResult[];
}

export interface FetchReportResult {
  status: number;
  report: StoredReport | null;
}

export async function fetchReport(id: string): Promise<FetchReportResult> {
  const res = await request(
    "GET",
    `/api/labs/reports/${encodeURIComponent(id)}/`,
  );
  const body = await readJson(res);
  const ok = res.status === 200 && Array.isArray(body.results);
  return {
    status: res.status,
    report: ok ? (body as unknown as StoredReport) : null,
  };
}

export type RangeStatus =
  | "inside"
  | "below"
  | "above"
  | "threshold_one_side_only"
  | "no_range"
  | "not_comparable";

export interface RangeSourceRef {
  name?: string;
  version?: string;
  url?: string;
}

/** One of the three ranges; every field except status may be absent. */
export interface RangeObject {
  status: RangeStatus;
  /** With `no_range` or `not_comparable`: the code of what is missing. */
  reason?: string;
  /** Safety threshold only: the side without a bound, so not checked. */
  unchecked_side?: "low" | "high" | null;
  low?: string | null;
  high?: string | null;
  unit?: string;
  source?: RangeSourceRef | null;
  lab?: string;
  method?: string;
  population?: string;
  endpoint?: string;
  evidence_grade?: string;
  last_reviewed?: string;
}

export interface ResultRanges {
  result_id?: number;
  reported_value?: string;
  reported_unit?: string;
  reference_range?: RangeObject | null;
  optimal_range?: RangeObject | null;
  safety_threshold?: RangeObject | null;
  comparison_value?: string | null;
  comparison_unit?: string;
  converted?: boolean;
  conversion_source?: RangeSourceRef | null;
}

export type FetchRangesResult =
  | { kind: "ok"; ranges: ResultRanges }
  | { kind: "not_found" | "unauthorised" | "error" };

/** Placement of one stored result against its three ranges (docs/api-labs.md). */
export async function fetchResultRanges(id: number): Promise<FetchRangesResult> {
  const res = await request("GET", `/api/labs/results/${id}/ranges/`);
  if (res.status === 404) return { kind: "not_found" };
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  const body = await readJson(res);
  if (res.status !== 200) return { kind: "error" };
  return { kind: "ok", ranges: body as ResultRanges };
}

/** A datetime-local value read as browser-local time, with its UTC offset. */
export function withOffset(local: string): string {
  const date = new Date(local);
  const offset = -date.getTimezoneOffset();
  const sign = offset < 0 ? "-" : "+";
  const pad = (n: number) => String(Math.floor(Math.abs(n))).padStart(2, "0");
  const base = local.length === 16 ? `${local}:00` : local;
  return `${base}${sign}${pad(offset / 60)}:${pad(offset % 60)}`;
}

export type OwnerValidationState = "user_confirmed" | "disputed" | "retracted";

export type ValidationOutcome =
  | { kind: "ok"; result: ReportResult }
  | { kind: "invalid"; detail: string }
  | { kind: "not_found" | "unauthorised" | "error" };

/** Owner changes one result's validation state (docs/api-labs.md). */
export async function setValidationState(
  id: number,
  state: OwnerValidationState,
): Promise<ValidationOutcome> {
  const res = await request(
    "PATCH",
    `/api/labs/results/${id}/validation/`,
    JSON.stringify({ validation_state: state }),
  );
  if (res.status === 404) return { kind: "not_found" };
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  const body = await readJson(res);
  if (res.status === 400) {
    const list = messages(body.validation_state);
    return { kind: "invalid", detail: list[0] ?? detailOf(body) };
  }
  if (res.status !== 200 || typeof body.id !== "number") return { kind: "error" };
  return { kind: "ok", result: body as unknown as ReportResult };
}

export interface MarkerSource {
  name: string;
  version: string;
  url: string;
}

/** GET /api/labs/results/<id>/convert/ (openspec/contracts/m02/api.json, ResultConversion). */
export interface ResultConversion {
  result_id: number;
  reported_value: string;
  reported_unit: string;
  value: string;
  unit: string;
  converted: boolean;
  reason: "same_unit" | "no_conversion_known" | null;
  conversion_source: MarkerSource | null;
}

export type ConversionOutcome =
  | { kind: "ok"; conversion: ResultConversion }
  | { kind: "invalid"; detail: string }
  | { kind: "not_found" | "unauthorised" | "too_many" | "error" };

/** One result in a UCUM unit the user typed; only a stored, sourced conversion is used by the API. */
export async function fetchResultConversion(
  resultId: number,
  ucum: string,
): Promise<ConversionOutcome> {
  const res = await request(
    "GET",
    `/api/labs/results/${resultId}/convert/?unit=${encodeURIComponent(ucum)}`,
  );
  if (res.status === 404) return { kind: "not_found" };
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  if (res.status === 429) return { kind: "too_many" };
  const body = await readJson(res);
  if (res.status === 400) return { kind: "invalid", detail: messages(body.unit)[0] ?? "" };
  if (res.status !== 200 || typeof body.converted !== "boolean") return { kind: "error" };
  return { kind: "ok", conversion: body as unknown as ResultConversion };
}

export interface CalculatedInput {
  role: "numerator" | "denominator";
  lab_result_id: number;
  loinc_code: string;
  value_used: string;
  unit_used: string;
  reported_value: string;
  reported_unit: string;
  collected_at: string | null;
  reported_at: string | null;
  converted: boolean;
  conversion_source: MarkerSource | null;
}

export interface ComputedMarker {
  name: string;
  calculated: true;
  source: MarkerSource;
  status: "computed";
  value: string;
  unit_note: string;
  inputs: CalculatedInput[];
}

export interface NotComputableMarker {
  name: string;
  calculated: true;
  source: MarkerSource;
  status: "not_computable";
  value: null;
  reasons: string[];
}

export type CalculatedMarker = ComputedMarker | NotComputableMarker;

export type CalculatedOutcome =
  | { kind: "ok"; markers: CalculatedMarker[] }
  | { kind: "not_found" | "unauthorised" | "too_many" | "error" };

/** GET /api/labs/reports/<id>/calculated/: every stored definition, computed by the API. */
export async function fetchCalculatedMarkers(
  reportId: number | string,
): Promise<CalculatedOutcome> {
  const res = await request(
    "GET",
    `/api/labs/reports/${encodeURIComponent(String(reportId))}/calculated/`,
  );
  if (res.status === 404) return { kind: "not_found" };
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  if (res.status === 429) return { kind: "too_many" };
  const body = await readJson(res);
  if (res.status !== 200 || !Array.isArray(body.markers)) return { kind: "error" };
  return { kind: "ok", markers: body.markers as CalculatedMarker[] };
}

export interface PanelMarker {
  biomarker_id: number;
  loinc_code: string;
}

/** One organ-system panel (openspec/contracts/m02/api.json, PanelCompleteness). */
export interface PanelCompleteness {
  name: string;
  source: MarkerSource;
  expected_count: number;
  present_count: number;
  present: PanelMarker[];
  missing: PanelMarker[];
  last_collected_at: string | null;
  age_days: number | null;
  sparse: boolean;
}

export interface LabReportSummary {
  id: number;
  collected_at: string | null;
  laboratory: string | null;
  origin: string;
  result_count: number;
}

export type ReportListOutcome =
  | { kind: "ok"; count: number; hasNext: boolean; reports: LabReportSummary[] }
  | { kind: "unauthorised" | "error" };

/** GET /api/labs/reports/?page=n: the caller's own reports, newest first, 20 a page. */
export async function fetchLabReports(page: number): Promise<ReportListOutcome> {
  const res = await request("GET", `/api/labs/reports/?page=${page}`);
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  const body = await readJson(res);
  if (res.status !== 200 || !Array.isArray(body.results) || typeof body.count !== "number") {
    return { kind: "error" };
  }
  return {
    kind: "ok",
    count: body.count,
    hasNext: typeof body.next === "string",
    reports: body.results as LabReportSummary[],
  };
}

export type CompletenessOutcome =
  | { kind: "ok"; panels: PanelCompleteness[] }
  | { kind: "unauthorised" | "error" };

/** GET /api/labs/completeness/: per panel, how many expected markers have a result. */
export async function fetchCompleteness(): Promise<CompletenessOutcome> {
  const res = await request("GET", "/api/labs/completeness/");
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  const body = await readJson(res);
  if (res.status !== 200 || !Array.isArray(body.panels)) return { kind: "error" };
  return { kind: "ok", panels: body.panels as PanelCompleteness[] };
}

export type ExportOutcome =
  | { kind: "ok"; text: string; noRows: boolean }
  | { kind: "not_found" | "unauthorised" | "error" };

function exportProblem(status: number): ExportOutcome {
  if (status === 404) return { kind: "not_found" };
  if (status === 401 || status === 403) return { kind: "unauthorised" };
  return { kind: "error" };
}

function reportPath(reportId: number | string, tail: string): string {
  return `/api/labs/reports/${encodeURIComponent(String(reportId))}/${tail}`;
}

/** GET /api/labs/reports/<id>/fhir/: the Bundle text exactly as the server sent it. */
export async function fetchReportFhir(reportId: number | string): Promise<ExportOutcome> {
  const res = await request("GET", reportPath(reportId, "fhir/"));
  if (res.status !== 200) return exportProblem(res.status);
  return { kind: "ok", text: await res.text(), noRows: false };
}

/** GET /api/labs/reports/<id>/omop/: the text as sent; noRows when `rows` is empty (all retracted). */
export async function fetchReportOmop(reportId: number | string): Promise<ExportOutcome> {
  const res = await request("GET", reportPath(reportId, "omop/"));
  if (res.status !== 200) return exportProblem(res.status);
  const text = await res.text();
  let body: unknown;
  try {
    body = JSON.parse(text);
  } catch {
    return { kind: "error" };
  }
  const rows = (body as { rows?: unknown } | null)?.rows;
  if (!Array.isArray(rows)) return { kind: "error" };
  return { kind: "ok", text, noRows: rows.length === 0 };
}

/** One PhenoAge input as the API returns it (openspec/contracts/m02/api.json, PhenoAgeResult). */
export interface PhenoAgeInput {
  field: string;
  lab_result_id: number;
  value: number;
  unit: string;
  converted: boolean;
}

export interface PhenoAgeResult {
  phenoage_years: number;
  mortality_score: number;
  xb: number;
  constants_version: string;
  inputs: PhenoAgeInput[];
  method: string;
}

export type PhenoAgeOutcome =
  | { kind: "result"; result: PhenoAgeResult }
  | { kind: "refused"; reason: string; field: string | null }
  | { kind: "invalid_age" }
  | { kind: "not_found" | "unauthorised" | "error" };

/** GET /api/labs/reports/<id>/phenoage/?age_years=: the age is sent as typed and not stored. */
export async function fetchReportPhenoAge(
  reportId: number | string,
  ageYears: string,
): Promise<PhenoAgeOutcome> {
  const res = await request(
    "GET",
    `${reportPath(reportId, "phenoage/")}?age_years=${encodeURIComponent(ageYears)}`,
  );
  if (res.status === 404) return { kind: "not_found" };
  if (res.status === 401 || res.status === 403) return { kind: "unauthorised" };
  if (res.status === 400) return { kind: "invalid_age" };
  const body = await readJson(res);
  if (res.status !== 200) return { kind: "error" };
  const refusal = body.refusal as { reason?: unknown; field?: unknown } | undefined;
  if (refusal && typeof refusal.reason === "string") {
    const field = typeof refusal.field === "string" ? refusal.field : null;
    return { kind: "refused", reason: refusal.reason, field };
  }
  if (typeof body.phenoage_years !== "number" || !Array.isArray(body.inputs)) {
    return { kind: "error" };
  }
  return { kind: "result", result: body as unknown as PhenoAgeResult };
}

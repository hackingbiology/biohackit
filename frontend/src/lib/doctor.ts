// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client and types for the M09 doctor-sheet endpoints (openspec/contracts/m09/api.json).
// The owner calls send the session cookie and X-CSRFToken; public reads send no cookie.

import { csrfToken } from "@/lib/allauth";
import { isObject, type Fetched } from "@/lib/protocols";
import type { ProtocolRef, Source, Tile } from "@/lib/dashboard";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function isRecord(body: unknown): body is Record<string, unknown> {
  return typeof body === "object" && body !== null && !Array.isArray(body);
}

export interface Option {
  key: string;
  name: string | null;
  detail: string | null;
  default: boolean;
}

export interface SheetOptions {
  taking: Option[];
  therapies: Option[];
  markers: Option[];
  profile: Option[];
  sections: Option[];
  sheets: number;
  maximum: number;
  patient_label_max: number;
  note_max: number;
}

export interface SheetRequest {
  selection: string[];
  patient_label: string;
  note: string;
}

export interface SheetProfile {
  age: number | null;
  sex: string | null;
}

export interface SheetIntervention {
  key: string;
  name: string;
  amount: string;
  unit: string;
  basis: "absolute" | "per_body_weight";
  schedule: string;
  route: string;
  formulation: string;
  since: string | null;
  since_declared: boolean;
  protocol: ProtocolRef;
  goals: string[];
}

export interface SheetTherapyValue {
  name: string;
  value: string;
  unit: string;
}

export interface SheetTherapy {
  key: string;
  name: string;
  since: string;
  values: SheetTherapyValue[];
}

export interface SheetNutrition {
  pattern: string | null;
  window_start: string | null;
  window_end: string | null;
  carbohydrate: string | null;
  protein: string | null;
  fat: string | null;
}

export interface SheetExercise {
  activities: string[];
}

export interface SheetBody {
  schema_version: number;
  made_on: string;
  time_zone: "UTC";
  person: string;
  patient_label: string;
  note: string;
  profile: SheetProfile | null;
  taking: SheetIntervention[] | null;
  therapies: SheetTherapy[] | null;
  markers: Tile[] | null;
  nutrition: SheetNutrition | null;
  exercise: SheetExercise | null;
  alerts: "module_not_available";
  sources: Source[];
}

export interface Withdrawn {
  loinc_code: string;
  result: number;
  state: "disputed" | "retracted";
}

export interface Sheet {
  id: number;
  created_at: string;
  path: string;
  body: SheetBody;
  withdrawn: Withdrawn[];
}

export interface SheetLine {
  id: number;
  created_at: string;
  patient_label: string;
  path: string;
}

export interface SheetList {
  sheets: SheetLine[];
  maximum: number;
}

export type SheetRefusalCode =
  | "not_an_object"
  | "unknown_key"
  | "unknown_selection"
  | "empty_selection"
  | "too_long"
  | "wrong_type";

export interface SheetRefused {
  code: SheetRefusalCode;
  key: string | null;
  detail: string;
}

export interface SheetLimit {
  code: "too_many_sheets";
  maximum: number;
}

export interface SheetAnswer<T> {
  status: number;
  data: T | null;
  refused: SheetRefused | null;
  limit: SheetLimit | null;
}

async function readJson(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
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
  const body = await readJson(res);
  const ok = res.status === 200 && isObject(body);
  return { status: res.status, data: ok ? (body as T) : null, detail: "" };
}

function isRefused(body: unknown): body is SheetRefused {
  return (
    isRecord(body) &&
    typeof body.code === "string" &&
    (typeof body.key === "string" || body.key === null) &&
    typeof body.detail === "string"
  );
}

function isLimit(body: unknown): body is SheetLimit {
  return (
    isRecord(body) &&
    body.code === "too_many_sheets" &&
    typeof body.maximum === "number"
  );
}

async function postSheet<T>(path: string, request: SheetRequest): Promise<SheetAnswer<T>> {
  const res = await fetch(`${API_URL}${path}`, {
    method: "POST",
    credentials: "include",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken(),
    },
    body: JSON.stringify(request),
  });
  const body = await readJson(res);
  const okStatus = path.endsWith("/preview/") ? 200 : 201;
  const ok = res.status === okStatus && isObject(body);
  return {
    status: res.status,
    data: ok ? (body as T) : null,
    refused: res.status === 400 && isRefused(body) ? body : null,
    limit: res.status === 409 && isLimit(body) ? body : null,
  };
}

export function fetchSheetOptions(): Promise<Fetched<SheetOptions>> {
  return get("/api/doctor-sheets/options/", "include");
}

export function fetchSheets(): Promise<Fetched<SheetList>> {
  return get("/api/doctor-sheets/", "include");
}

export function fetchSheet(id: number | string): Promise<Fetched<Sheet>> {
  return get(`/api/doctor-sheets/${encodeURIComponent(String(id))}/`, "include");
}

export function previewSheet(request: SheetRequest): Promise<SheetAnswer<SheetBody>> {
  return postSheet("/api/doctor-sheets/preview/", request);
}

export function saveSheet(request: SheetRequest): Promise<SheetAnswer<Sheet>> {
  return postSheet("/api/doctor-sheets/", request);
}

export async function deleteSheet(id: number | string): Promise<number> {
  const res = await fetch(`${API_URL}/api/doctor-sheets/${encodeURIComponent(String(id))}/`, {
    method: "DELETE",
    credentials: "include",
    headers: { Accept: "application/json", "X-CSRFToken": csrfToken() },
  });
  return res.status;
}

export function fetchPublicSheets(displayName: string): Promise<Fetched<SheetList>> {
  return get(`/api/public/people/${encodeURIComponent(displayName)}/sheets/`, "omit");
}

export function fetchPublicSheet(
  displayName: string,
  id: number | string,
): Promise<Fetched<Sheet>> {
  return get(
    `/api/public/people/${encodeURIComponent(displayName)}/sheets/${encodeURIComponent(String(id))}/`,
    "omit",
  );
}

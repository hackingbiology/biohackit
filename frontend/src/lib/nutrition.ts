// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the owner nutrition endpoints under /api/protocols/nutrition/ (backend/protocols/nutrition_views.py).
// Shapes follow `_plan_data`, `adherence_data` and `tdee_status`. Values are shown as received; a refusal's
// text is read from the API body, never guessed. The browser session cookie plus X-CSRFToken authenticate.

import { csrfToken } from "@/lib/allauth";
import type { Fetched } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const BASE = "/api/protocols/nutrition";

export const PATTERNS = [
  "omad",
  "calorie_restriction",
  "intermittent_fasting",
  "conventional",
] as const;
export type Pattern = (typeof PATTERNS)[number];

export type AdherenceState = "followed" | "deviated";

/** What the owner declared; the window and the split are null when left empty. */
export interface Plan {
  pattern: Pattern;
  window_start: string | null;
  window_end: string | null;
  carbohydrate_percent: string | null;
  protein_percent: string | null;
  fat_percent: string | null;
  updated_at: string;
}

/** What is sent on PUT: every key, null for a part that is left empty. */
export type PlanInput = Omit<Plan, "updated_at">;

/** One day; `state` is null for a day with no row (never an implied state). */
export interface Day {
  date: string;
  state: AdherenceState | null;
  note: string;
  state_set_at: string | null;
}

export interface Missing {
  code: string;
  message: string;
  fields?: string[];
}

/** The TDEE read: `value` is null until a formula with a cited source is stored. */
export interface Tdee {
  value: null;
  missing: Missing[];
}

const isObject = (body: unknown): body is Record<string, unknown> =>
  typeof body === "object" && body !== null && !Array.isArray(body);

async function readJson(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

/** The first message of a 400 body, as "<field>: <message>" unless it is a general `detail`. */
function refusalOf(body: unknown): string {
  if (!isObject(body)) return "";
  for (const [key, value] of Object.entries(body)) {
    const message = typeof value === "string" ? value : Array.isArray(value) ? value[0] : null;
    if (typeof message === "string") return key === "detail" ? message : `${key}: ${message}`;
  }
  return "";
}

async function call<T>(
  method: "GET" | "PUT" | "DELETE",
  path: string,
  fits: (body: unknown) => boolean,
  payload?: unknown,
): Promise<Fetched<T>> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken();
  if (payload !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${API_URL}${BASE}${path}`, {
    method,
    credentials: "include",
    headers,
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  const body = method === "DELETE" ? null : await readJson(res);
  const ok = method === "DELETE" ? res.status === 204 : res.status === 200 && fits(body);
  return {
    status: res.status,
    data: ok && method !== "DELETE" ? (body as T) : null,
    detail: res.status === 400 ? refusalOf(body) : "",
  };
}

const isPlan = (body: unknown): boolean => isObject(body) && typeof body.pattern === "string";
const isDay = (body: unknown): boolean =>
  isObject(body) && typeof body.date === "string" && "state" in body;
const isTdee = (body: unknown): boolean =>
  isObject(body) && body.value === null && Array.isArray(body.missing);

/** 404 means no plan is declared yet. */
export const fetchPlan = () => call<Plan>("GET", "/plan/", isPlan);
export const savePlan = (input: PlanInput) => call<Plan>("PUT", "/plan/", isPlan, input);

/** 404 means the day has no entry. */
export const fetchDay = (date: string) => call<Day>("GET", `/adherence/${date}/`, isDay);

export const saveDay = (date: string, state: AdherenceState, note: string | null) =>
  call<Day>("PUT", `/adherence/${date}/`, isDay, { state, note });

/** The status is 204 when the entry was cleared and 404 when there was none. */
export const clearDay = (date: string) =>
  call<null>("DELETE", `/adherence/${date}/`, () => true);

export async function fetchDays(from: string, to: string): Promise<Fetched<Day[]>> {
  const res = await call<{ days: Day[] }>(
    "GET",
    `/adherence/?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`,
    (body) => isObject(body) && Array.isArray(body.days),
  );
  return { status: res.status, data: res.data?.days ?? null, detail: res.detail };
}

export const fetchTdee = () => call<Tdee>("GET", "/tdee/", isTdee);

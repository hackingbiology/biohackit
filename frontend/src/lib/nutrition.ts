// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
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

export const isObject = (body: unknown): body is Record<string, unknown> =>
  typeof body === "object" && body !== null && !Array.isArray(body);

async function readJson(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

const SHARE_LABELS: Record<string, string> = {
  carbohydrate_percent: "Carbohydrate",
  protein_percent: "Protein",
  fat_percent: "Fat",
};
const WINDOW_LABELS: Record<string, string> = {
  window_start: "Eating window starts",
  window_end: "Eating window ends",
};

/** Known backend refusals as plain words, using the labels the user sees; null for any other text. */
function plainRefusal(message: string): string | null {
  if (message.startsWith("pattern must be one of")) return "Choose an eating pattern.";
  if (message.startsWith("give all of carbohydrate_percent"))
    return "Give all three shares (Carbohydrate, Protein, Fat), or leave all empty.";
  if (message === "give both window_start and window_end, or neither")
    return "Give both eating window times, or leave both empty.";
  if (message === "window_start and window_end must differ")
    return "The eating window must start and end at different times.";
  const negative = /^(\w+) must not be negative$/.exec(message);
  if (negative && SHARE_LABELS[negative[1]]) return `${SHARE_LABELS[negative[1]]} must not be negative.`;
  const clock = /^(\w+) must be a 24-hour time/.exec(message);
  if (clock && WINDOW_LABELS[clock[1]]) return `${WINDOW_LABELS[clock[1]]} must be a time such as 12:00.`;
  return null;
}

/** The first message of a 400 body, in plain words when known, else as received ("<field>: <message>"). */
export function refusalOf(body: unknown): string {
  if (!isObject(body)) return "";
  for (const [key, value] of Object.entries(body)) {
    const message = typeof value === "string" ? value : Array.isArray(value) ? value[0] : null;
    if (typeof message !== "string") continue;
    const plain = plainRefusal(message);
    if (plain) return plain;
    return key === "detail" ? message : `${key}: ${message}`;
  }
  return "";
}

/** One owner-API call (also used by lib/exercise.ts): `base` is the route prefix, `refuse` reads a 400 body. */
export async function callOwner<T>(
  base: string,
  refuse: (body: unknown) => string,
  method: "GET" | "PUT" | "DELETE",
  path: string,
  fits: (body: unknown) => boolean,
  payload?: unknown,
): Promise<Fetched<T>> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken();
  if (payload !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${API_URL}${base}${path}`, {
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
    detail: res.status === 400 ? refuse(body) : "",
  };
}

const call = <T>(
  method: "GET" | "PUT" | "DELETE",
  path: string,
  fits: (body: unknown) => boolean,
  payload?: unknown,
) => callOwner<T>(BASE, refusalOf, method, path, fits, payload);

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

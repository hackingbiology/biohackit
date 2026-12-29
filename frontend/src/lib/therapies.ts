// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the owner therapy endpoints under /api/protocols/ (backend/protocols/therapy_views.py).
// Shapes follow `_type_data`, `_therapy_data` and `_session_data`. A parameter has a name and a unit and nothing
// else: no default, minimum or maximum is sent or shown. A session nobody marked has `state` null.

import { csrfToken } from "@/lib/allauth";
import type { Cadence } from "@/lib/exercise";
import { isObject } from "@/lib/nutrition";
import type { Fetched } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const BASE = "/api/protocols";

export interface Parameter {
  name: string;
  unit: string;
}

export interface TherapyType {
  id: number;
  name: string;
  parameters: Parameter[];
}

/** One stored value; the API gives `value` as a plain decimal string. */
export interface ValueRow {
  parameter: string;
  value: string;
  unit: string;
}

export interface Therapy {
  id: number;
  therapy_type: number;
  therapy_type_name: string;
  cadence: Cadence;
  start_date: string;
  values: ValueRow[];
}

export interface SessionRow {
  id: number;
  therapy: number;
  due_date: string;
  occurrence_index: number;
  state: string | null;
  state_set_at: string | null;
}

export interface SessionPage {
  count: number;
  next: string | null;
  results: SessionRow[];
}

export interface TherapyInput {
  therapy_type: number;
  cadence: Cadence;
  start_date: string;
  values: ValueRow[];
}

/** Known backend refusals as plain words; null for any other text. */
function plainRefusal(message: string, key: string): string | null {
  if (message.startsWith("must be a date") && (key === "from" || key === "to"))
    return key === "from" ? "Give the first day of the window." : "Give the last day of the window.";
  const ahead = /^sessions can be created up to (\d+) days ahead \(until (\S+)\)$/.exec(message);
  if (ahead) return `Sessions can be created up to ${ahead[1]} days ahead, until ${ahead[2]}. Choose an earlier last day.`;
  const back = /^sessions can be created up to (\d+) days back \(from (\S+)\)$/.exec(message);
  if (back) return `Sessions can be created up to ${back[1]} days back, from ${back[2]}. Choose a later first day.`;
  const cap = /^a therapy can store at most (\d+) sessions$/.exec(message);
  if (cap) return `A therapy can store at most ${cap[1]} sessions. This window would go over that, so choose a shorter one.`;
  if (message.startsWith("state must be one of")) return "Choose done, partial, skipped or missed.";
  if (message === "name is required") return "Give the therapy type a name.";
  if (message === "parameter name is required") return "Every parameter needs a name.";
  if (message === "parameter unit is required") return "Every parameter needs a unit.";
  if (message.startsWith("parameter names must be unique")) return "Two parameters have the same name.";
  if (message.startsWith("value must be a plain decimal"))
    return "Give each value as a plain number such as 6, 0.5 or -3.";
  const needsUnit = /^the value of (.+) needs a unit$/.exec(message);
  if (needsUnit) return `Give a unit for the value of ${needsUnit[1]}.`;
  const unitIs = /^the unit of (.+) must be (.+)$/.exec(message);
  if (unitIs) return `The unit of ${unitIs[1]} must be ${unitIs[2]}.`;
  if (message === "days_of_week must not be empty") return "Choose at least one weekday.";
  if (message.startsWith("interval_days")) return "Give the number of days between sessions, 1 or more.";
  if (message.startsWith("times_per_day")) return "Sessions per day must be a whole number from 1 to 24.";
  if (message.startsWith("mode must be one of")) return "Choose how often: every day, on weekdays or every few days.";
  if (message.startsWith("must be a date")) return "Give a start date.";
  if (message === "is not one of your therapy types.") return "Choose one of your therapy types.";
  if (message === "must be the id of a therapy type.") return "Choose a therapy type.";
  return null;
}

function refusalOf(body: unknown): string {
  if (!isObject(body)) return "";
  for (const [key, value] of Object.entries(body)) {
    const message = typeof value === "string" ? value : Array.isArray(value) ? value[0] : null;
    if (typeof message !== "string") continue;
    return plainRefusal(message, key) ?? (key === "detail" ? message : `${key}: ${message}`);
  }
  return "";
}

async function call<T>(
  method: "GET" | "POST",
  path: string,
  fits: (body: unknown) => boolean,
  payload?: unknown,
  okStatus: number = method === "POST" ? 201 : 200,
): Promise<Fetched<T>> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method === "POST") {
    headers["X-CSRFToken"] = csrfToken();
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(API_URL + BASE + path, {
    method,
    credentials: "include",
    headers,
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  const ok = res.status === okStatus && fits(body);
  return {
    status: res.status,
    data: ok ? (body as T) : null,
    detail: res.status === 400 ? refusalOf(body) : "",
  };
}

const isType = (b: unknown): boolean =>
  isObject(b) && typeof b.id === "number" && typeof b.name === "string" && Array.isArray(b.parameters);
const isTherapy = (b: unknown): boolean =>
  isObject(b) && typeof b.id === "number" && typeof b.therapy_type === "number" && Array.isArray(b.values);
const isSessionRow = (b: unknown): boolean =>
  isObject(b) && typeof b.due_date === "string" && typeof b.occurrence_index === "number" && "state" in b;

export const fetchTypes = () =>
  call<TherapyType[]>("GET", "/therapy-types/", (b) => Array.isArray(b) && b.every(isType));
export const createType = (name: string, parameters: Parameter[]) =>
  call<TherapyType>("POST", "/therapy-types/", isType, { name, parameters });

export const fetchTherapies = () =>
  call<Therapy[]>("GET", "/therapies/", (b) => Array.isArray(b) && b.every(isTherapy));
export const createTherapy = (input: TherapyInput) => call<Therapy>("POST", "/therapies/", isTherapy, input);

/** One page of stored sessions, oldest first; 404 means the therapy is not yours or does not exist. */
export const fetchSessions = (therapyId: number, page: number) =>
  call<SessionPage>(
    "GET",
    "/therapies/" + therapyId + "/sessions/?page=" + page,
    (b) => isObject(b) && Array.isArray(b.results) && b.results.every(isSessionRow),
  );

/** Create the missing sessions of a date window, all pending; the reply lists the window's sessions (200). */
export const generateSessions = (therapyId: number, from: string, to: string) =>
  call<SessionRow[]>(
    "POST",
    "/therapies/" + therapyId + "/sessions/",
    (b) => Array.isArray(b) && b.every(isSessionRow),
    { from, to },
    200,
  );

/** Mark one session done, partial, skipped or missed (200). The API has no way to clear a state. */
export const setSessionState = (sessionId: number, state: string) =>
  call<SessionRow>("POST", "/therapy-sessions/" + sessionId + "/state/", isSessionRow, { state }, 200);

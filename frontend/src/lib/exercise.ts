// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the owner exercise endpoints under /api/protocols/exercise/ (backend/protocols/exercise_views.py).
// Shapes follow `profile_data` and `session_data`. The API stores no sets, load, duration, intensity or MET,
// so none is sent or shown. A session nobody marked has `state` null: no state is ever implied.

import { isObject, callOwner } from "@/lib/nutrition";
import type { Fetched } from "@/lib/protocols";

const BASE = "/api/protocols/exercise";

export const KINDS = ["strength", "cardio", "mobility"] as const;
export type Kind = (typeof KINDS)[number];

export const SESSION_STATES = ["done", "partial", "skipped", "missed"] as const;
export type SessionState = (typeof SESSION_STATES)[number];

export const MODES = ["daily", "days_of_week", "interval"] as const;
export type Mode = (typeof MODES)[number];

/** A typed cadence as stored by core.cadence: only the part its mode uses is non-null. */
export interface Cadence {
  mode: Mode;
  times_per_day: number | string;
  days_of_week: number[] | null;
  interval_days: number | string | null;
}

/** What the owner declared. A cadence is null for an activity with no schedule. */
export interface Profile {
  strength: boolean;
  cardio: boolean;
  mobility: boolean;
  hiit: boolean;
  strength_cadence: Cadence | null;
  cardio_cadence: Cadence | null;
  mobility_cadence: Cadence | null;
  start_date: string | null;
  updated_at: string;
}

/** What is sent on PUT: every key, null for a part that is left empty. */
export type ProfileInput = Omit<Profile, "updated_at">;

export interface SessionKey {
  date: string;
  kind: Kind;
  occurrence_index: number;
}

/** One due or marked session; `state` is null when nobody marked it. */
export interface Session extends SessionKey {
  state: SessionState | null;
  note: string;
  state_set_at: string | null;
}

/** Known backend refusals as plain words; null for any other text. */
function plainRefusal(message: string): string | null {
  if (message.startsWith("start_date must be a date")) return "Give a start date when you set a schedule.";
  if (message.startsWith("start_date can be given only")) return "A start date only goes with a schedule.";
  if (message === "days_of_week must not be empty") return "Choose at least one weekday.";
  if (message.startsWith("interval_days")) return "Give the number of days between sessions, 1 or more.";
  if (message.startsWith("times_per_day")) return "Sessions per day must be a whole number from 1 to 24.";
  if (message === "a day that has not come yet cannot be logged")
    return "A day that has not come yet cannot be logged.";
  if (message.startsWith("note must be text")) return "The note must be at most 500 characters.";
  if (message.startsWith("state must be one of")) return "Choose done, partial, skipped or missed.";
  return null;
}

function refusalOf(body: unknown): string {
  if (!isObject(body)) return "";
  for (const [key, value] of Object.entries(body)) {
    const message = typeof value === "string" ? value : Array.isArray(value) ? value[0] : null;
    if (typeof message !== "string") continue;
    return plainRefusal(message) ?? (key === "detail" ? message : `${key}: ${message}`);
  }
  return "";
}

const call = <T>(
  method: "GET" | "PUT" | "DELETE",
  path: string,
  fits: (body: unknown) => boolean,
  payload?: unknown,
) => callOwner<T>(BASE, refusalOf, method, path, fits, payload);

const isProfile = (body: unknown): boolean => isObject(body) && typeof body.hiit === "boolean";
const isSession = (body: unknown): boolean =>
  isObject(body) &&
  typeof body.date === "string" &&
  typeof body.kind === "string" &&
  typeof body.occurrence_index === "number" &&
  "state" in body;

const sessionPath = (s: SessionKey): string => `/sessions/${s.date}/${s.kind}/${s.occurrence_index}/`;

/** 404 means no profile is declared yet. */
export const fetchProfile = () => call<Profile>("GET", "/profile/", isProfile);
export const saveProfile = (input: ProfileInput) => call<Profile>("PUT", "/profile/", isProfile, input);

/** The sessions due or marked on one day, in the API's order. */
export async function fetchSessions(date: string): Promise<Fetched<Session[]>> {
  const res = await call<{ sessions: Session[] }>(
    "GET",
    `/sessions/?date=${encodeURIComponent(date)}`,
    (body) => isObject(body) && Array.isArray(body.sessions) && body.sessions.every(isSession),
  );
  return { status: res.status, data: res.data?.sessions ?? null, detail: res.detail };
}

export const saveSession = (key: SessionKey, state: SessionState, note: string | null) =>
  call<Session>("PUT", sessionPath(key), isSession, { state, note });

/** The status is 204 when the mark was cleared and 404 when there was none. */
export const clearSession = (key: SessionKey) => call<null>("DELETE", sessionPath(key), () => true);

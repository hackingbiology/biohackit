// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET /api/daily-log/intakes/?date= and for PUT (mark) and DELETE (clear) on the
// `mark_url` of each intake (backend/protocols/daily_schedule.py, daily_log_views.py). The dose and
// slot are read from the plan; the PUT body holds the state and, for a partial intake only, an
// amount and a unit.

import { csrfToken } from "@/lib/allauth";
import { isObject } from "@/lib/nutrition";
import type { Fetched } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const INTAKE_STATES = ["done", "partial", "skipped", "missed"] as const;
export type IntakeState = (typeof INTAKE_STATES)[number];

export interface IntakeDose {
  amount: string;
  unit: string;
  basis: "absolute" | "per_body_weight";
}

export interface Intake {
  /** The id of the stored mark; null until the intake is marked. `mark_url` names the row. */
  id: number | null;
  mark_url: string;
  intervention: string;
  slot: string;
  dose: IntakeDose;
  state: string | null;
  /** Marked under an earlier version of the plan, and not asked by the present one. */
  marked_before_change: boolean;
}

export interface IntakeGroup {
  slot: string;
  intakes: Intake[];
}

/** An intervention of an active protocol without a typed schedule: it is never due. */
export interface NoSchedule {
  protocol: number;
  protocol_title: string;
  intervention_key: string;
  intervention: string;
  /** The free text of the plan; can be empty. */
  schedule: string;
}

export interface IntakeDay {
  date: string;
  groups: IntakeGroup[];
  no_schedule: NoSchedule[];
  /** An active protocol has a typed schedule, also when nothing is due on the day. */
  has_schedule: boolean;
}

export interface SavedState {
  id: number;
  state: string | null;
  amount: string | null;
  unit: string;
}

export function isIntakeState(value: string): value is IntakeState {
  return (INTAKE_STATES as readonly string[]).includes(value);
}

function isDose(value: unknown): value is IntakeDose {
  return (
    isObject(value) &&
    typeof value.amount === "string" &&
    typeof value.unit === "string" &&
    (value.basis === "absolute" || value.basis === "per_body_weight")
  );
}

function isIntake(value: unknown): value is Intake {
  return (
    isObject(value) &&
    (value.id === null || typeof value.id === "number") &&
    typeof value.mark_url === "string" &&
    typeof value.intervention === "string" &&
    typeof value.slot === "string" &&
    isDose(value.dose) &&
    typeof value.marked_before_change === "boolean" &&
    (value.state === null || typeof value.state === "string")
  );
}

function isGroup(value: unknown): value is IntakeGroup {
  return (
    isObject(value) &&
    typeof value.slot === "string" &&
    Array.isArray(value.intakes) &&
    value.intakes.every(isIntake)
  );
}

export function isNoSchedule(value: unknown): value is NoSchedule {
  return (
    isObject(value) &&
    typeof value.protocol === "number" &&
    typeof value.protocol_title === "string" &&
    typeof value.intervention_key === "string" &&
    typeof value.intervention === "string" &&
    typeof value.schedule === "string"
  );
}

const isDay = (body: unknown): body is IntakeDay =>
  isObject(body) &&
  typeof body.date === "string" &&
  Array.isArray(body.groups) &&
  body.groups.every(isGroup) &&
  Array.isArray(body.no_schedule) &&
  body.no_schedule.every(isNoSchedule) &&
  typeof body.has_schedule === "boolean";

const isSaved = (body: unknown): body is SavedState =>
  isObject(body) &&
  typeof body.id === "number" &&
  (body.state === null || typeof body.state === "string") &&
  (body.amount === null || typeof body.amount === "string") &&
  typeof body.unit === "string";

async function readBody(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

/** The text of a 400 body (`{"detail": ...}` or `{"date": ...}`), else "". */
function refusalOf(body: unknown): string {
  if (!isObject(body)) return "";
  for (const value of Object.values(body)) {
    const message = Array.isArray(value) ? value[0] : value;
    if (typeof message === "string") return message;
  }
  return "";
}

/**
 * The name to show for each intake of a day, by `mark_url`. Intakes that share a name are numbered
 * in list order ("Item A, intake 2"), whatever intervention or protocol they come from; the order
 * does not depend on the marks. `pattern` is the translated text with {n}.
 */
export function intakeNames(
  rows: { mark_url: string; name: string }[],
  pattern: string,
): Map<string, string> {
  const urls = new Map<string, string[]>();
  for (const { name, mark_url } of rows) urls.set(name, [...(urls.get(name) ?? []), mark_url]);
  return new Map(
    rows.map(({ name, mark_url }) => {
      const same = urls.get(name) ?? [];
      const number = String(same.indexOf(mark_url) + 1);
      return [mark_url, same.length > 1 ? `${name}, ${pattern.replace("{n}", number)}` : name];
    }),
  );
}

/** Due intakes of one day (YYYY-MM-DD), grouped by slot, with the dose and unit of the plan. */
export async function fetchIntakes(date: string): Promise<Fetched<IntakeDay>> {
  const res = await fetch(`${API_URL}/api/daily-log/intakes/?date=${encodeURIComponent(date)}`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  const body = await readBody(res);
  return {
    status: res.status,
    data: res.status === 200 && isDay(body) ? body : null,
    detail: res.status === 400 ? refusalOf(body) : "",
  };
}

export interface StateInput {
  state: IntakeState;
  /** Only with `partial`, and only together with a unit. */
  amount?: string;
  unit?: string;
}

function send(method: "PUT" | "DELETE", url: string, payload?: Record<string, string>) {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-CSRFToken": csrfToken(),
  };
  if (payload) headers["Content-Type"] = "application/json";
  return fetch(`${API_URL}${url}`, {
    method,
    credentials: "include",
    headers,
    body: payload && JSON.stringify(payload),
  });
}

/** Mark one intake. Only `state`, `amount` and `unit` are ever sent: the dose is never typed again. */
export async function setIntakeState(url: string, input: StateInput): Promise<Fetched<SavedState>> {
  const payload: Record<string, string> = { state: input.state };
  if (input.amount !== undefined && input.unit !== undefined) {
    payload.amount = input.amount;
    payload.unit = input.unit;
  }
  const res = await send("PUT", url, payload);
  const body = await readBody(res);
  return {
    status: res.status,
    data: res.status === 200 && isSaved(body) ? body : null,
    detail: res.status === 400 ? refusalOf(body) : "",
  };
}

/** Clear the mark of one intake. The answer has no body: 204 means that it has no mark now. */
export async function clearIntakeState(url: string): Promise<{ status: number; detail: string }> {
  const res = await send("DELETE", url);
  return { status: res.status, detail: res.status === 400 ? refusalOf(await readBody(res)) : "" };
}

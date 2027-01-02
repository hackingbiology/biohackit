// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET and PATCH /api/me/about (openspec/contracts/m00/api.json).

import { csrfToken } from "@/lib/allauth";
import { isObject } from "@/lib/nutrition";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const ABOUT_FIELDS = ["date_of_birth", "sex", "height_cm"] as const;
export type AboutField = (typeof ABOUT_FIELDS)[number];
/** The values of the form: the empty text is "not given". */
export type About = Record<AboutField, string>;

/** Refusals of one field (backend/accounts/about.py) that have words of their own. */
export const REFUSALS = [
  "date_invalid", "date_in_future", "sex_unknown", "height_invalid", "height_does_not_fit",
] as const;
export type Refusal = (typeof REFUSALS)[number];

/** `uncertain`: no usable answer came, so a change may have been saved or not. */
export type Problem = "signIn" | "refused" | "tooFast" | "uncertain";
export type Answer =
  | { kind: "ok"; about: About }
  | { kind: "field"; field: AboutField; code: Refusal }
  | { kind: Problem };

const PROBLEMS = new Map<number, Problem>([
  [400, "refused"], [401, "signIn"], [403, "refused"], [429, "tooFast"],
]);

const textOrNull = (value: unknown) => value === null || typeof value === "string";

function readAbout(body: unknown): About | null {
  if (!isObject(body) || !ABOUT_FIELDS.every((field) => textOrNull(body[field]))) return null;
  const text = (field: AboutField) => String(body[field] ?? "");
  return {
    date_of_birth: text("date_of_birth"),
    sex: text("sex"),
    height_cm: text("height_cm").replace(/\.0$/, ""),
  };
}

function readRefusal(body: unknown): Answer | null {
  if (!isObject(body)) return null;
  const field = ABOUT_FIELDS.find((name) => name === body.field);
  const code = REFUSALS.find((name) => name === body.code);
  return field && code ? { kind: "field", field, code } : null;
}

async function call(method: "GET" | "PATCH", data?: unknown): Promise<Answer> {
  const res = await fetch(`${API_URL}/api/me/about`, {
    method,
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    body: data === undefined ? undefined : JSON.stringify(data),
  }).catch(() => null);
  if (!res) return { kind: "uncertain" };
  const body: unknown = await res.json().catch(() => null);
  const about = res.status === 200 ? readAbout(body) : null;
  if (about) return { kind: "ok", about };
  return (res.status === 400 && readRefusal(body)) || { kind: PROBLEMS.get(res.status) ?? "uncertain" };
}

export const fetchAbout = () => call("GET");

/** What the person typed, as it is sent: no spaces around it, and a point in the height. */
function clean(field: AboutField, typed: string): string {
  return field === "height_cm" ? typed.trim().replace(",", ".") : typed;
}

/** Only the fields that differ from what is stored, or all when that is not known; an empty one is cleared. */
export function changesOf(stored: About | null, typed: About): Partial<Record<AboutField, string | null>> {
  const changed = ABOUT_FIELDS.filter((field) => clean(field, typed[field]) !== stored?.[field]);
  return Object.fromEntries(changed.map((field) => [field, clean(field, typed[field]) || null]));
}

export const saveAbout = (changes: ReturnType<typeof changesOf>) => call("PATCH", changes);

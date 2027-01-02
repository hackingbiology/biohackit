// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for openspec/contracts/drafts/api.json. Text of a draft is untrusted: show it as plain text.

import { csrfToken } from "@/lib/allauth";
import type { Locale } from "@/lib/i18n";
import { isObject } from "@/lib/nutrition";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface DraftSummary {
  id: number;
  state: "open" | "expired";
  version: number;
  created_at: string;
  expires_at: string;
}

export interface DraftLine {
  id: number;
  kind: "profile" | "intake" | "ingredient" | "lab_report" | "lab_result";
  parent: number | null;
  values: Record<string, string | boolean | null>;
  origin: string | null;
  substance: { name: string } | null;
  biomarker: { name: string } | null;
  warnings: { code: string; field: string }[];
  confirmation: { id: number; confirmed_at: string; undo_until: string } | null;
}

export interface Draft extends DraftSummary {
  lines: DraftLine[];
}

/** A marker of the site, that the person can choose for a result. */
export interface Marker {
  loinc_code: string;
  name: string;
}

/** What the person changes on a line: only the fields that differ. */
export interface Correction {
  values?: Record<string, string>;
  loinc_code?: string;
}

/** The answer to a correction. `readAgain`: the draft on the page was read after that answer. */
export interface Corrected extends Outcome {
  readAgain: boolean;
}

/** What the server said about single lines. `sameDay`: the record has another value or unit; it stops nothing. */
export interface Answers {
  blocked: { line: number; code: string }[];
  duplicates: { line: number; validation_state: string | null }[];
  sameDay: { line: number; value: string; unit: string; validation_state: string }[];
}

/** `uncertain`: no usable answer came, so it may have worked or not. */
type Kind =
  | "ok" | "invalid" | "tooMany" | "blocked" | "duplicates" | "changed" | "undoLate" | "undoChanged"
  | "refused" | "signIn" | "notFound" | "tooFast" | "uncertain";

/** By code of the answer, or else by status. */
const KINDS = new Map<string | number, Kind>([
  ["too_many_drafts", "tooMany"], ["lines_blocked", "blocked"], ["already_in_record", "duplicates"],
  ["version_changed", "changed"], ["already_confirmed", "changed"], ["expired", "changed"],
  ["undo_expired", "undoLate"], ["changed_since", "undoChanged"],
  [400, "refused"], [401, "signIn"], [403, "refused"], [404, "notFound"], [429, "tooFast"],
]);

export interface Outcome {
  kind: Kind;
  code: string;
  path: string;
  draft: Draft | null;
  answers: Answers;
}

const isDraft = (body: unknown): body is Draft =>
  isObject(body) && typeof body.id === "number" && Array.isArray(body.lines);

const listOf = <T>(value: unknown): T[] => (Array.isArray(value) ? (value as T[]) : []);

/** Status 0: the server could not be reached. */
async function call(method: "GET" | "POST" | "PATCH" | "DELETE", path: string, data?: unknown): Promise<[number, unknown]> {
  const res = await fetch(`${API_URL}/api/drafts/${path}`, {
    method,
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    body: data === undefined ? undefined : JSON.stringify(data),
  }).catch(() => null);
  return res ? [res.status, await res.json().catch(() => null)] : [0, null];
}

function kindOf(status: number, code: string): Kind {
  if (status >= 200 && status < 300) return "ok";
  return KINDS.get(code) ?? (status === 400 && code ? "invalid" : KINDS.get(status)) ?? "uncertain";
}

async function ask(...request: Parameters<typeof call>): Promise<Outcome> {
  const [status, json] = await call(...request);
  const body = isObject(json) ? json : {};
  const code = typeof body.code === "string" ? body.code : "";
  const draft = isDraft(body) ? body : body.draft;
  return {
    kind: kindOf(status, code),
    code,
    path: String(body.path ?? ""),
    draft: isDraft(draft) ? draft : null,
    answers: {
      blocked: code === "lines_blocked" ? listOf(body.lines) : [],
      duplicates: listOf(body.duplicates),
      sameDay: listOf(body.same_day),
    },
  };
}

/** Removes only the code marks of a chat around the whole text (Q2909). The rest is untouched. */
function withoutCodeMarks(text: string): string {
  const fenced = /^\s*(`{3,})[^`\n]*\n([\s\S]*)\n[ \t]*\1\s*$/.exec(text);
  return fenced ? fenced[2] : text;
}

export async function fetchDrafts(): Promise<DraftSummary[] | null> {
  const [status, json] = await call("GET", "");
  return status === 200 && Array.isArray(json) ? json : null;
}

/** Every marker of the site, or null when the list did not come. */
export async function fetchMarkers(): Promise<Marker[] | null> {
  const [status, json] = await call("GET", "markers/");
  return status === 200 && Array.isArray(json) ? json : null;
}

export const correctLine = ({ id, version }: Draft, line: number, change: Correction) =>
  ask("PATCH", `${id}/lines/${line}/`, { version, ...change });

export const fetchDraft =(id: number) => ask("GET", `${id}/`);
export const sendBlock = (text: string) => ask("POST", "", { block: withoutCodeMarks(text) });
export const undoConfirmation = (id: number) => ask("POST", `confirmations/${id}/undo/`);
export const discardDraft = (id: number) => ask("DELETE", `${id}/`);

/** `again`: lines to store although the server said they are already there. */
export const confirmLines = ({ id, version }: Draft, lines: number[], again: number[]) =>
  ask("POST", `${id}/confirm/`, { version, lines, ...(again.length > 0 ? { accept_duplicates: again } : {}) });

/** `text` with its {date}, in the time zone of the person. */
export function withMoment(text: string, iso: string, locale: Locale): string {
  const options = { dateStyle: "medium", timeStyle: "short" } as const;
  const moment = new Intl.DateTimeFormat(locale === "en" ? "en-GB" : locale, options).format(new Date(iso));
  return text.replace("{date}", moment);
}

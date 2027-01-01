// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET /api/daily-log/today/ (backend/protocols/today.py), and for the action on a
// whole time of day and its undo, POST and DELETE /api/daily-log/intakes/bulk/
// (backend/protocols/daily_log_views.py). The browser session cookie plus the X-CSRFToken
// header authenticate them.

import { csrfToken } from "@/lib/allauth";
import { isNoSchedule, type NoSchedule } from "@/lib/intakes";
import { isObject } from "@/lib/nutrition";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type ItemKind = "intake" | "therapy_session" | "exercise_session";

export interface TodayItem {
  kind: ItemKind;
  name: string;
  time: string | null;
  state: string | null;
  mark_url: string;
  mark_method: "POST" | "PUT";
}

export interface TodayResult {
  status: number;
  items: TodayItem[];
  /** What is never due because it has no schedule; not among the items. */
  noSchedule: NoSchedule[];
}

/** Local calendar date as YYYY-MM-DD (not UTC, so "today" is the user's today). */
export function localDate(now: Date = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${now.getFullYear()}-${month}-${day}`;
}

function send(method: "GET" | "POST" | "PUT" | "DELETE", path: string, body?: string) {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-CSRFToken": csrfToken(),
  };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  return fetch(`${API_URL}${path}`, {
    method,
    credentials: "include",
    headers,
    body,
  });
}

function isItem(value: unknown): value is TodayItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.kind === "string" &&
    typeof item.name === "string" &&
    typeof item.mark_url === "string" &&
    (item.mark_method === "POST" || item.mark_method === "PUT")
  );
}

export async function fetchToday(date: string): Promise<TodayResult> {
  const res = await send("GET", `/api/daily-log/today/?date=${date}`);
  if (!res.ok) return { status: res.status, items: [], noSchedule: [] };
  const body: unknown = await res.json().catch(() => null);
  const raw = body as { items?: unknown; no_schedule?: unknown } | null;
  const items = Array.isArray(raw?.items) ? raw.items.filter(isItem) : [];
  const noSchedule = Array.isArray(raw?.no_schedule) ? raw.no_schedule.filter(isNoSchedule) : [];
  return { status: res.status, items, noSchedule };
}

/** `alreadyMarked`: the plan changed today and the same intake has a mark (409). */
export type MarkResult = "done" | "alreadyMarked" | "failed";

/** Marks one item done with body {"state": "done"}, with the method and address the item gives. */
export async function markDone(item: TodayItem): Promise<MarkResult> {
  const res = await send(item.mark_method, item.mark_url, JSON.stringify({ state: "done" }));
  if (res.status === 409) return "alreadyMarked";
  return res.ok ? "done" : "failed";
}

/** One intake of a group action, named as in its `mark_url`. */
export interface GroupItem {
  protocol: number;
  version: number;
  key: number;
  occurrence: number;
}

/** What a group action marked. Sent back as it is, it undoes the action. */
export interface MarkedGroup {
  date: string;
  /** The moment all its marks have; null when it marked nothing. */
  marked_at: string | null;
  items: GroupItem[];
}

/** `changed`: an intake of the group is no longer in the list of the day (404). */
export type GroupFailure = "changed" | "tooMany" | "signedOut" | "failed";

const GROUP_PATH = "/api/daily-log/intakes/bulk/";
const ADDRESS = /^\/api\/daily-log\/intakes\/(\d+)\/(\d+)\/(\d+)\/(\d{4}-\d{2}-\d{2})\/(\d+)\/$/;

/** The day and the numbers in the address of an intake; null for any other address. */
function parsed(markUrl: string): { date: string; item: GroupItem } | null {
  const found = ADDRESS.exec(markUrl);
  if (found === null) return null;
  const [protocol, version, key, occurrence] = [1, 2, 3, 5].map((n) => Number(found[n]));
  return { date: found[4], item: { protocol, version, key, occurrence } };
}

/** An intake that a group action can mark: due, not marked, with an address of its own. */
export function canJoinGroup(item: TodayItem): boolean {
  return item.kind === "intake" && item.state === null && parsed(item.mark_url) !== null;
}

/** The `mark_url` of each intake of a group. */
export function groupUrls({ date, items }: Pick<MarkedGroup, "date" | "items">): string[] {
  return items.map(
    (i) => `/api/daily-log/intakes/${i.protocol}/${i.version}/${i.key}/${date}/${i.occurrence}/`,
  );
}

const isGroupItem = (value: unknown): value is GroupItem =>
  isObject(value) &&
  [value.protocol, value.version, value.key, value.occurrence].every((n) => typeof n === "number");

async function sendGroup(
  method: "POST" | "DELETE",
  body: object,
): Promise<MarkedGroup | GroupFailure> {
  const res = await send(method, GROUP_PATH, JSON.stringify(body));
  if (res.status === 404) return "changed";
  if (res.status === 429) return "tooMany";
  if (res.status === 401 || res.status === 403) return "signedOut";
  const answer: unknown = res.ok ? await res.json().catch(() => null) : null;
  if (!isObject(answer) || typeof answer.date !== "string") return "failed";
  if (!Array.isArray(answer.items) || !answer.items.every(isGroupItem)) return "failed";
  const marked_at = typeof answer.marked_at === "string" ? answer.marked_at : null;
  return { date: answer.date, marked_at, items: answer.items };
}

/** Marks these intakes of one day as done with one request; the answer names those it marked. */
export async function markGroup(items: TodayItem[]): Promise<MarkedGroup | GroupFailure> {
  const found = items.map((i) => parsed(i.mark_url)).filter((a) => a !== null);
  if (found.length === 0) return "failed";
  return sendGroup("POST", { date: found[0].date, items: found.map((a) => a.item) });
}

/** Removes the marks of a group action that nobody changed since; the answer names them. */
export async function undoGroup(group: MarkedGroup): Promise<MarkedGroup | GroupFailure> {
  return sendGroup("DELETE", group);
}

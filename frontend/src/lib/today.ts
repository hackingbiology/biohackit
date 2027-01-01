// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET /api/daily-log/today/ (backend/protocols/today.py). The browser
// session cookie plus the X-CSRFToken header authenticate it.

import { csrfToken } from "@/lib/allauth";
import { isNoSchedule, type NoSchedule } from "@/lib/intakes";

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

function send(method: "GET" | "POST" | "PUT", path: string, body?: string) {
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

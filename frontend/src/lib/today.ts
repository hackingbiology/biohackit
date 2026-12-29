// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET /api/daily-log/today/ (backend/protocols/today.py). The browser
// session cookie plus the X-CSRFToken header authenticate it.

import { csrfToken } from "@/lib/allauth";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type ItemKind = "intake" | "therapy_session" | "exercise_session";

export interface TodayItem {
  kind: ItemKind;
  name: string;
  time: string | null;
  state: string | null;
  mark_url: string;
}

export interface TodayResult {
  status: number;
  items: TodayItem[];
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
    typeof item.mark_url === "string"
  );
}

export async function fetchToday(date: string): Promise<TodayResult> {
  const res = await send("GET", `/api/daily-log/today/?date=${date}`);
  if (!res.ok) return { status: res.status, items: [] };
  const body: unknown = await res.json().catch(() => null);
  const raw = (body as { items?: unknown } | null)?.items;
  const items = Array.isArray(raw) ? raw.filter(isItem) : [];
  return { status: res.status, items };
}

/**
 * Marks one item done with body {"state": "done"}. Intakes and therapy sessions
 * take POST; an exercise session takes PUT (protocols/exercise_views.py).
 */
export async function markDone(item: TodayItem): Promise<boolean> {
  const method = item.kind === "exercise_session" ? "PUT" : "POST";
  const res = await send(method, item.mark_url, JSON.stringify({ state: "done" }));
  return res.ok;
}

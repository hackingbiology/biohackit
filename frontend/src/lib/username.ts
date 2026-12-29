// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET/PATCH /api/me/username (backend/accounts/views.py). The browser
// session cookie plus the X-CSRFToken header authenticate it.

import { csrfToken } from "@/lib/allauth";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const ENDPOINT = `${API_URL}/api/me/username`;

/** Refusal codes of the backend (accounts/usernames.py); each has a translated text. */
export type UsernameProblem =
  | "empty"
  | "email"
  | "length"
  | "characters"
  | "taken";

export interface UsernameState {
  username: string | null;
  suggestion: string | null;
}

export type SaveResult =
  | { ok: true; username: string }
  | { ok: false; problem: UsernameProblem | "unknown" };

const PROBLEMS: readonly string[] = [
  "empty",
  "email",
  "length",
  "characters",
  "taken",
];

function send(method: "GET" | "PATCH", body?: string): Promise<Response> {
  return fetch(ENDPOINT, {
    method,
    credentials: "include",
    headers: {
      Accept: "application/json",
      "X-CSRFToken": csrfToken(),
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body,
  });
}

/** The caller's username state, or null when it cannot be read. */
export async function fetchUsername(): Promise<UsernameState | null> {
  const res = await send("GET");
  if (!res.ok) return null;
  const body = (await res.json().catch(() => null)) as {
    username?: unknown;
    suggestion?: unknown;
  } | null;
  if (body === null || typeof body !== "object") return null;
  const { username, suggestion } = body;
  if (username !== null && typeof username !== "string") return null;
  return {
    username,
    suggestion: typeof suggestion === "string" ? suggestion : null,
  };
}

export async function saveUsername(value: string): Promise<SaveResult> {
  const res = await send("PATCH", JSON.stringify({ username: value }));
  const body = (await res.json().catch(() => null)) as {
    username?: unknown;
    code?: unknown;
  } | null;
  if (res.ok && typeof body?.username === "string") {
    return { ok: true, username: body.username };
  }
  const code = body?.code;
  const known = typeof code === "string" && PROBLEMS.includes(code);
  return { ok: false, problem: known ? (code as UsernameProblem) : "unknown" };
}

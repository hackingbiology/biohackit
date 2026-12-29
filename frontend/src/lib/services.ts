// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for GET /api/services/ (backend/core/services_status.py): which optional
// services are configured. The browser session cookie authenticates it.

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type MailKind = "file" | "console" | "smtp" | "other";

export interface ServicesStatus {
  email: MailKind;
  ai: "not_configured";
  ocr: "not_configured";
}

const MAIL_KINDS: readonly string[] = ["file", "console", "smtp", "other"];

function isStatus(body: unknown): body is ServicesStatus {
  if (typeof body !== "object" || body === null) return false;
  const b = body as Record<string, unknown>;
  return (
    typeof b.email === "string" &&
    MAIL_KINDS.includes(b.email) &&
    b.ai === "not_configured" &&
    b.ocr === "not_configured"
  );
}

/** The services status, or null when the request failed or the answer is not understood. */
export async function loadServicesStatus(): Promise<ServicesStatus | null> {
  try {
    const res = await fetch(`${API_URL}/api/services/`, { credentials: "include" });
    if (!res.ok) return null;
    const body: unknown = await res.json();
    return isStatus(body) ? body : null;
  } catch {
    return null;
  }
}

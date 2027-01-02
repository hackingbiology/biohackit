// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface DemoPersona {
  display_name: string;
  username: string;
  password: string;
}

/** The demo users, or null when the backend is not in demo mode (404). */
export async function fetchPersonas(): Promise<DemoPersona[] | null> {
  try {
    const res = await fetch(`${API_URL}/api/demo/personas`);
    if (!res.ok) return null;
    return (await res.json()) as DemoPersona[];
  } catch {
    return null;
  }
}

/** undefined while loading, null outside demo mode, the personas in demo mode. */
export function useDemoPersonas(): DemoPersona[] | null | undefined {
  const [personas, setPersonas] = useState<DemoPersona[] | null | undefined>(
    undefined,
  );
  useEffect(() => {
    let live = true;
    fetchPersonas().then((p) => live && setPersonas(p));
    return () => {
      live = false;
    };
  }, []);
  return personas;
}

/** Only the 404 of the route says that this is not a demo; any other failure is "unknown". */
async function fetchDemoSite(): Promise<"demo" | "notDemo" | "unknown"> {
  try {
    const res = await fetch(`${API_URL}/api/demo/personas`);
    if (res.ok) return "demo";
    return res.status === 404 ? "notDemo" : "unknown";
  } catch {
    return "unknown";
  }
}

/** undefined while loading. For a page that must not take a failure for "not a demo". */
export function useDemoSite(): "demo" | "notDemo" | "unknown" | undefined {
  const [site, setSite] = useState<"demo" | "notDemo" | "unknown">();
  useEffect(() => {
    let live = true;
    void fetchDemoSite().then((answer) => live && setSite(answer));
    return () => {
      live = false;
    };
  }, []);
  return site;
}

/** Demo sign-in by username (demo users only); true when a session was started. */
export async function demoLogin(
  username: string,
  password: string,
): Promise<boolean> {
  const res = await fetch(`${API_URL}/api/demo/login`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  return res.ok;
}

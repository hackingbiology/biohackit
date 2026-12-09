// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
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

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { notFound, useRouter } from "next/navigation";
import { isAuthenticated, loginWithPassword } from "@/lib/allauth";
import { useBrowserLocale } from "@/lib/browser-locale";
import { useDemoPersonas } from "@/lib/demo";
import { demoStrings } from "@/lib/i18n";

const inputClass =
  "block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-slate-500";
const btnClass =
  "w-full rounded-lg border border-slate-300 dark:border-slate-600 px-4 py-2.5 text-sm font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-500";

// Demo entry (x05 b1): outside demo mode the backend answers 404 and so does this page.
export default function DemoPage() {
  const router = useRouter();
  const t = demoStrings[useBrowserLocale()];
  const personas = useDemoPersonas();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(false);

  if (personas === undefined) return null;
  if (personas === null) notFound();

  async function signIn(e: React.FormEvent) {
    e.preventDefault();
    setError(false);
    try {
      const r = await loginWithPassword(username, password);
      if (isAuthenticated(r)) router.push("/today");
      else setError(true);
    } catch {
      setError(true);
    }
  }

  return (
    <main className="mx-auto max-w-sm space-y-6 p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">{t.intro}</p>
      </div>
      <ul className="space-y-2">
        {personas.map((p) => (
          <li key={p.username}>
            <button
              type="button"
              className={btnClass}
              onClick={() => {
                setUsername(p.username);
                setPassword(p.password);
              }}
            >
              {t.choose}: {p.display_name}
            </button>
          </li>
        ))}
      </ul>
      <form onSubmit={signIn} className="space-y-3">
        <label htmlFor="demo-username" className="block text-sm font-medium">
          {t.username}
        </label>
        <input
          id="demo-username"
          autoComplete="username"
          required
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          className={inputClass}
        />
        <label htmlFor="demo-password" className="block text-sm font-medium">
          {t.password}
        </label>
        <input
          id="demo-password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className={inputClass}
        />
        <button type="submit" className={btnClass}>
          {t.signIn}
        </button>
      </form>
      {error && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {t.error}
        </p>
      )}
    </main>
  );
}

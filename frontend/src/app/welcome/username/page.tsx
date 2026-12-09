// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { usernameStrings } from "@/lib/i18n";
import { safeNext } from "@/lib/safe-next";
import { fetchUsername, saveUsername } from "@/lib/username";
import type { UsernameProblem } from "@/lib/username";

const inputClass =
  "block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500";
const btnClass =
  "w-full min-h-11 rounded-lg border border-slate-300 dark:border-slate-600 px-4 py-2.5 text-sm font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-500 disabled:opacity-60";

function nextPath(): string {
  const next = new URLSearchParams(window.location.search).get("next");
  return safeNext(next, window.location.origin);
}

// Shown once after the first sign-in (RequireSignIn sends users without a
// username here). Pre-filled from the social handle when there is one.
export default function ChooseUsernamePage() {
  const router = useRouter();
  const t = usernameStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [value, setValue] = useState("");
  const [problem, setProblem] = useState<UsernameProblem | "unknown" | null>(
    null,
  );
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let live = true;
    fetchUsername()
      .then((state) => {
        if (live && state) setValue(state.username ?? state.suggestion ?? "");
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem(null);
    setSaving(true);
    try {
      const result = await saveUsername(value.trim());
      if (result.ok) router.replace(nextPath());
      else setProblem(result.problem);
    } catch {
      setProblem("unknown");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="mx-auto max-w-sm space-y-6 p-6 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">{t.intro}</p>
      </div>
      <form onSubmit={submit} className="space-y-3" noValidate>
        <label htmlFor="username" className="block text-sm font-medium">
          {t.label}
        </label>
        <input
          id="username"
          name="username"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          required
          maxLength={30}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          aria-describedby={problem ? "username-hint username-error" : "username-hint"}
          aria-invalid={problem !== null}
          className={inputClass}
        />
        <p
          id="username-hint"
          className="text-sm text-slate-600 dark:text-slate-300"
        >
          {t.hint}
        </p>
        {problem && (
          <p
            id="username-error"
            role="alert"
            className="text-sm text-red-700 dark:text-red-300"
          >
            {t.problems[problem]}
          </p>
        )}
        <button type="submit" disabled={saving} className={btnClass}>
          {saving ? t.saving : t.save}
        </button>
      </form>
    </main>
  );
}

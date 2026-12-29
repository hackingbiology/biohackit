// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { useBrowserLocale } from "@/lib/browser-locale";
import { usernameStrings } from "@/lib/i18n";
import { fetchUsername, saveUsername } from "@/lib/username";
import type { UsernameProblem } from "@/lib/username";

const inputClass =
  "block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500";
const btnClass =
  "w-full min-h-11 rounded-lg border border-slate-300 dark:border-slate-600 px-4 py-2.5 text-sm font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-500 disabled:opacity-60";

/**
 * The username field shared by the first-time chooser and /settings. It loads
 * GET /api/me/username (pre-filling the current name, else the suggestion),
 * saves with PATCH and shows the API's refusal reasons next to the field.
 */
export function UsernameForm({
  saveLabel,
  saveLang,
  onLoaded,
  onFailed,
  onSaved,
}: {
  saveLabel: string;
  /** Language of saveLabel when it differs from the page language (WCAG 3.1.2). */
  saveLang?: string;
  onLoaded?: (username: string | null) => void;
  /** Called when the current username could not be read (a refusal, a bad answer or no network). */
  onFailed?: () => void;
  onSaved: (username: string) => void;
}) {
  const t = usernameStrings[useBrowserLocale()];
  const [value, setValue] = useState("");
  const [problem, setProblem] = useState<UsernameProblem | "unknown" | null>(
    null,
  );
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let live = true;
    fetchUsername()
      .then((state) => {
        if (!live) return;
        if (!state) {
          onFailed?.();
          return;
        }
        setValue(state.username ?? state.suggestion ?? "");
        onLoaded?.(state.username);
      })
      .catch(() => live && onFailed?.());
    return () => {
      live = false;
    };
    // Load once; the callback identity must not retrigger the request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem(null);
    setSaving(true);
    try {
      const result = await saveUsername(value.trim());
      if (result.ok) onSaved(result.username);
      else setProblem(result.problem);
    } catch {
      setProblem("unknown");
    } finally {
      setSaving(false);
    }
  }

  return (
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
      <p id="username-hint" className="text-sm text-slate-600 dark:text-slate-300">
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
      <button
        type="submit"
        disabled={saving}
        lang={saving ? undefined : saveLang}
        className={btnClass}
      >
        {saving ? t.saving : saveLabel}
      </button>
    </form>
  );
}

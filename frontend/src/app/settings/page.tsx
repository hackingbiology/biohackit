// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { UsernameForm } from "@/components/UsernameForm";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { settingsStrings } from "@/lib/i18n";

// Profile settings: see and change the username later (spec "Override later").
export default function SettingsPage() {
  const locale = useBrowserLocale();
  const t = settingsStrings[locale];
  // IT/ZH fall back to EN strings: mark them so the language is exposed (WCAG 3.1.2).
  const textLang = locale === "en" ? undefined : "en";
  useDocumentTitle(t.title);
  // "not set yet" only when the API answered username null; until then or after a failed read, say so.
  const [current, setCurrent] = useState<string | null>(null);
  const [read, setRead] = useState<"loading" | "loaded" | "failed">("loading");
  const [announcement, setAnnouncement] = useState("");

  const shown =
    read === "loading" ? t.loading : read === "failed" ? t.loadFailed : (current ?? t.none);

  return (
    <main className="mx-auto max-w-sm space-y-6 p-6 pb-20 sm:p-8">
      <div className="space-y-1" lang={textLang}>
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">{t.intro}</p>
      </div>
      <p lang={textLang}>
        <span className="text-sm font-medium">{t.current}</span>{" "}
        <strong data-testid="current-username">{shown}</strong>
      </p>
      <p role="status" aria-live="polite" lang={textLang} className="text-sm">
        {announcement}
      </p>
      <UsernameForm
        saveLabel={t.save}
        saveLang={textLang}
        onLoaded={(name) => {
          setCurrent(name);
          setRead("loaded");
        }}
        onFailed={() => setRead("failed")}
        onSaved={(name) => {
          setCurrent(name);
          setRead("loaded");
          setAnnouncement(`${t.saved} ${name}`);
        }}
      />
    </main>
  );
}

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { UsernameForm } from "@/components/UsernameForm";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { settingsStrings } from "@/lib/i18n";
import { loadServicesStatus, type ServicesStatus } from "@/lib/services";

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
  const [services, setServices] = useState<ServicesStatus | null | "loading">("loading");
  useEffect(() => {
    let live = true;
    void loadServicesStatus().then((s) => {
      if (live) setServices(s);
    });
    return () => {
      live = false;
    };
  }, []);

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
      <section aria-labelledby="services-heading" className="space-y-2" lang={textLang}>
        <h2 id="services-heading" className="text-lg font-semibold">
          {t.servicesHeading}
        </h2>
        <p className="text-sm text-slate-600 dark:text-slate-300">{t.servicesIntro}</p>
        {services === "loading" || services === null ? (
          <p className="text-sm">
            {services === "loading" ? t.servicesLoading : t.servicesFailed}
          </p>
        ) : (
          <ul className="space-y-1 text-sm" data-testid="services-list">
            <li>
              <strong>{t.emailLabel}:</strong> {t.mailKinds[services.email]}
            </li>
            <li>
              <strong>{t.aiLabel}:</strong> {t.notConfigured}
            </li>
            <li>
              <strong>{t.ocrLabel}:</strong> {t.notConfigured}
            </li>
          </ul>
        )}
      </section>
    </main>
  );
}

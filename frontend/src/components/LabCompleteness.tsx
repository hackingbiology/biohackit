// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// Completeness and freshness per organ-system panel (GET /api/labs/completeness/).
// Every number shown is from the API; the only derived text is the relative time,
// from age_days alone (Q2245).

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  fetchCompleteness,
  type CompletenessOutcome,
  type PanelCompleteness,
  type PanelMarker,
} from "@/lib/labs";
import { labStrings, type LabStrings, type Locale } from "@/lib/i18n";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";

type Load = { kind: "loading" } | CompletenessOutcome;

const DAYS_PER_MONTH = 30;
const MAX_DAYS = 30;

/** Up to 30 days in days, otherwise whole months = floor(age_days / 30). */
export function relativeAge(ageDays: number, locale: Locale): string {
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
  if (ageDays <= MAX_DAYS) return rtf.format(-ageDays, "day");
  return rtf.format(-Math.floor(ageDays / DAYS_PER_MONTH), "month");
}

function heading(p: PanelCompleteness, t: LabStrings, locale: Locale): string {
  const when =
    p.age_days === null ? t.complNoDate : p.age_days < 0 ? t.complFuture : relativeAge(p.age_days, locale);
  return t.complHeading
    .replace("{name}", p.name)
    .replace("{present}", String(p.present_count))
    .replace("{expected}", String(p.expected_count))
    .replace("{when}", when);
}

function Codes({ label, markers, none }: { label: string; markers: PanelMarker[]; none: string }) {
  return (
    <div>
      <h3 className="font-semibold">{label}</h3>
      {markers.length === 0 ? (
        <p>{none}</p>
      ) : (
        <ul className="flex flex-wrap gap-2">
          {markers.map((m) => (
            <li key={m.biomarker_id} className="rounded border px-2 py-1 font-mono text-sm">
              {m.loinc_code}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Panel({ p, t, id, locale }: { p: PanelCompleteness; t: LabStrings; id: string; locale: Locale }) {
  const { name, version, url } = p.source;
  return (
    <section className="space-y-3 rounded border p-4" aria-labelledby={id}>
      <h2 id={id} className="text-lg font-bold">
        {heading(p, t, locale)}
      </h2>
      {p.sparse && <p>{t.complSparse}</p>}
      <Codes label={t.complPresent} markers={p.present} none={t.complNone} />
      <Codes label={t.complMissing} markers={p.missing} none={t.complNone} />
      <details>
        <summary className="min-h-11 cursor-pointer font-semibold">{t.complSource}</summary>
        <p className="break-words">
          {t.complSourceLine.replace("{name}", name).replace("{version}", version).replace("{url}", url)}
        </p>
      </details>
    </section>
  );
}

export function LabCompleteness() {
  const locale = useBrowserLocale();
  const t = labStrings[locale];
  useDocumentTitle(t.complTitle);
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const retried = useRef(false);

  useEffect(() => {
    let live = true;
    fetchCompleteness()
      .then((o) => {
        if (!live) return;
        setLoad(o);
        if (retried.current) {
          retried.current = false;
          queueMicrotask(() => headingRef.current?.focus());
        }
      })
      .catch(() => live && setLoad({ kind: "error" }));
    return () => {
      live = false;
    };
  }, [attempt]);

  function retry() {
    retried.current = true;
    setLoad({ kind: "loading" });
    setAttempt((n) => n + 1);
  }

  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4 pb-20 sm:p-8">
      <h1 ref={headingRef} tabIndex={-1} className="text-2xl font-bold outline-none">{t.complTitle}</h1>
      <p>{t.complIntro}</p>
      {load.kind === "loading" && <p role="status">{t.complLoading}</p>}
      {load.kind === "unauthorised" && (
        <p role="alert">
          {t.complSignIn}{" "}
          <Link href="/sign-in" className="underline">
            {t.signInLink}
          </Link>
        </p>
      )}
      {load.kind === "error" && (
        <div role="alert" className="space-y-2">
          <p>{t.complError}</p>
          <button
            type="button"
            onClick={retry}
            className="inline-flex min-h-11 items-center rounded-lg bg-slate-900 px-5 py-3 text-sm font-semibold text-white dark:bg-slate-100 dark:text-slate-900"
          >
            {t.complRetry}
          </button>
        </div>
      )}
      {load.kind === "ok" && load.panels.length === 0 && <p>{t.complEmpty}</p>}
      {load.kind === "ok" && load.panels.map((p, i) => <Panel key={p.name} p={p} t={t} id={`panel-${i}`} locale={locale} />)}
    </main>
  );
}

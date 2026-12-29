// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// The signed-in user's own lab reports (GET /api/labs/reports/), newest first, paged.
// Every value shown comes from the API; nothing is computed here.

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { fetchLabReports, type LabReportSummary, type ReportListOutcome } from "@/lib/labs";
import { labStrings, type LabStrings } from "@/lib/i18n";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";

type Load = { kind: "loading" } | ReportListOutcome;

const BUTTON =
  "inline-flex min-h-11 items-center rounded-lg bg-slate-900 px-5 py-3 text-sm font-semibold text-white dark:bg-slate-100 dark:text-slate-900";
const LINK = "inline-flex min-h-11 items-center underline underline-offset-4";

function when(r: LabReportSummary, t: LabStrings): string {
  return r.collected_at === null ? t.listNoDate : r.collected_at.slice(0, 10);
}

function Item({ r, t }: { r: LabReportSummary; t: LabStrings }) {
  const origin = r.origin === "import" ? t.listOriginImport : t.listOriginManual;
  return (
    <li className="rounded border p-3">
      <p className="font-semibold">{when(r, t)}</p>
      <p>{r.laboratory ?? t.listNoLab}</p>
      <p>
        {origin} · {t.listResults.replace("{n}", String(r.result_count))}
      </p>
      <Link href={`/labs/reports/${r.id}`} className={LINK}>
        {t.listOpen.replace("{id}", String(r.id))}
      </Link>
    </li>
  );
}

export function LabReportList() {
  const t = labStrings[useBrowserLocale()];
  useDocumentTitle(t.listTitle);
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  const [page, setPage] = useState(1);
  const [attempt, setAttempt] = useState(0);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const moved = useRef(false);

  useEffect(() => {
    let live = true;
    fetchLabReports(page)
      .then((o) => {
        if (!live) return;
        setLoad(o);
        if (moved.current) {
          moved.current = false;
          queueMicrotask(() => headingRef.current?.focus());
        }
      })
      .catch(() => live && setLoad({ kind: "error" }));
    return () => {
      live = false;
    };
  }, [page, attempt]);

  function go(next: number) {
    moved.current = true;
    setLoad({ kind: "loading" });
    setPage(next);
  }

  function retry() {
    moved.current = true;
    setLoad({ kind: "loading" });
    setAttempt((n) => n + 1);
  }

  return (
    <main lang="en" className="mx-auto max-w-3xl space-y-4 p-4 pb-20 sm:p-8">
      <h1 ref={headingRef} tabIndex={-1} className="text-2xl font-bold outline-none">
        {t.listTitle}
      </h1>
      <p>{t.listIntro}</p>
      <nav aria-label={t.listActions} className="flex flex-wrap gap-x-4">
        <Link href="/labs/import" className={LINK}>
          {t.importLink}
        </Link>
        <Link href="/labs/import/getbased" className={LINK}>
          {t.getbasedLink}
        </Link>
        <Link href="/labs/new" className={LINK}>
          {t.newLink}
        </Link>
        <Link href="/labs/completeness" className={LINK}>
          {t.complLink}
        </Link>
      </nav>
      {load.kind === "loading" && <p role="status">{t.listLoading}</p>}
      {load.kind === "unauthorised" && (
        <p role="alert">
          {t.listSignIn}{" "}
          <Link href="/sign-in" className="underline">
            {t.signInLink}
          </Link>
        </p>
      )}
      {load.kind === "error" && (
        <div role="alert" className="space-y-2">
          <p>{t.listError}</p>
          <button type="button" onClick={retry} className={BUTTON}>
            {t.listRetry}
          </button>
        </div>
      )}
      {load.kind === "ok" && load.reports.length === 0 && <p>{t.listEmpty}</p>}
      {load.kind === "ok" && load.reports.length > 0 && (
        <>
          <ul className="space-y-3">
            {load.reports.map((r) => (
              <Item key={r.id} r={r} t={t} />
            ))}
          </ul>
          <div className="flex flex-wrap items-center gap-3">
            {page > 1 && (
              <button type="button" onClick={() => go(page - 1)} className={BUTTON}>
                {t.listPrevious}
              </button>
            )}
            <span>{t.listPage.replace("{page}", String(page))}</span>
            {load.hasNext && (
              <button type="button" onClick={() => go(page + 1)} className={BUTTON}>
                {t.listNext}
              </button>
            )}
          </div>
        </>
      )}
    </main>
  );
}

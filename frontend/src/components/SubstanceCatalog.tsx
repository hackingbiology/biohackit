// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useState } from "react";
import { useLoaded } from "@/components/ProtocolBits";
import { SubstanceCard } from "@/components/SubstanceCard";
import { SubstanceLookup } from "@/components/SubstanceLookup";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { substanceStrings } from "@/lib/i18n";
import { fetchSubstances, filterByName } from "@/lib/substances";

/** The signed-in catalog page: the list as the API returns it, a name filter, and the name lookup. */
export function SubstanceCatalog() {
  const locale = useBrowserLocale();
  const t = substanceStrings[locale];
  useDocumentTitle(t.title);
  const { load, data } = useLoaded("substances", fetchSubstances);
  const [text, setText] = useState("");

  const shown = data ? filterByName(data, text) : [];
  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-6 p-4 sm:p-8">
      <h1 className="text-2xl font-bold">{t.heading}</h1>
      <p>{t.intro}</p>
      <p>
        <Link href="/substances/check" className="underline">
          {t.checkLink}
        </Link>
      </p>
      <p>
        <Link href="/substances/review" className="underline">
          {t.reviewLink}
        </Link>
      </p>
      <SubstanceLookup t={t} />
      <section aria-labelledby="substance-list-heading" className="space-y-3">
        <h2 id="substance-list-heading" className="text-xl font-semibold">
          {t.listHeading}
        </h2>
        {load === "loading" && <p>{t.loading}</p>}
        {load === "signIn" && (
          <p>
            {t.signIn}{" "}
            <Link href="/sign-in" className="underline">
              {t.signInLink}
            </Link>
          </p>
        )}
        {(load === "error" || load === "refused" || load === "notFound") && <p>{t.genericError}</p>}
        {load === "ok" && data && data.length === 0 && <p>{t.empty}</p>}
        {load === "ok" && data && data.length > 0 && (
          <>
            <div className="space-y-1">
              <label htmlFor="substance-filter" className="block font-medium">
                {t.filterLabel}
              </label>
              <p id="substance-filter-hint" className="text-sm">
                {t.filterHint}
              </p>
              <input
                id="substance-filter"
                type="text"
                value={text}
                onChange={(e) => setText(e.target.value)}
                aria-describedby="substance-filter-hint"
                className="w-full min-h-11 rounded border p-2"
              />
            </div>
            <p role="status" aria-live="polite">
              {shown.length === 0 ? t.noMatch : `${t.count} ${shown.length}`}
            </p>
            {shown.length > 0 && (
              <ul className="space-y-3">
                {shown.map((s) => (
                  <li key={s.id} className="rounded border border-slate-700 p-3">
                    <SubstanceCard substance={s} t={t} />
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </section>
    </main>
  );
}

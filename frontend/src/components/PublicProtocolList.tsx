// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { LevelLabel, OriginWord, PublicProblem, usePublicLoaded } from "@/components/PublicProtocolBits";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { libraryStrings, protocolStrings } from "@/lib/i18n";
import { fetchPublicProtocols, libraryHref } from "@/lib/public-protocols";

/** The published protocols, readable by anyone; only what the public API returns. */
export function PublicProtocolList() {
  const locale = useBrowserLocale();
  const l = libraryStrings[locale];
  const t = protocolStrings[locale];
  useDocumentTitle(l.titleList);
  const { load, data } = usePublicLoaded("list", fetchPublicProtocols);

  if (load !== "ok" || !data) {
    return <PublicProblem load={load === "ok" ? "error" : load} l={l} heading={l.listTitle} />;
  }
  return (
    <main lang={l.lang} className="mx-auto max-w-3xl space-y-4 p-4 pb-20 sm:p-8">
      <h1 className="text-2xl font-bold">{l.listTitle}</h1>
      <p>{l.listIntro}</p>
      <p className="text-sm">{l.levelNote}</p>
      {data.length === 0 ? (
        <p role="status">{l.empty}</p>
      ) : (
        <ul className="space-y-3">
          {data.map((p) => (
            <li key={p.id} className="rounded border border-slate-700 p-3">
              <Link href={libraryHref(p.id)} className="text-lg font-semibold underline">
                {p.title}
              </Link>
              <ul className="mt-1 space-y-1 text-sm">
                <li>
                  <OriginWord origin={p.origin} t={t} />
                </li>
                <li>
                  <LevelLabel level={p.level} l={l} />
                </li>
                <li>{l.publishedVersion.replace("{n}", String(p.published_version))}</li>
              </ul>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}

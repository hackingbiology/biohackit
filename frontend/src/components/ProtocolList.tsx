// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import {
  levelWords,
  originWords,
  ProblemView,
  stateWords,
  useLoaded,
  wordOf,
} from "@/components/ProtocolBits";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { navStrings, protocolStrings } from "@/lib/i18n";
import { fetchProtocols } from "@/lib/protocols";
import { takingStrings } from "@/lib/taking-strings";

export function ProtocolList() {
  const locale = useBrowserLocale();
  const t = protocolStrings[locale];
  useDocumentTitle(t.titleList);
  const { load, data, detail } = useLoaded("list", fetchProtocols);

  if (load !== "ok" || !data) {
    const back = { href: "/today", label: navStrings[locale].today };
    return <ProblemView load={load === "ok" ? "error" : load} detail={detail} t={t} back={back} />;
  }
  const origins = originWords(t);
  const levels = levelWords(t);
  const states = stateWords(t);
  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-4 p-4 sm:p-8">
      <h1 className="text-2xl font-bold">{t.listTitle}</h1>
      <p>{t.listIntro}</p>
      <p>
        <Link href="/protocols/new" className="inline-flex min-h-11 items-center rounded border px-4 py-2 font-medium underline">
          {t.newProtocol}
        </Link>
      </p>
      <p>
        <Link href="/taking" className="inline-flex min-h-11 items-center underline underline-offset-4">
          {takingStrings[locale].title}
        </Link>
      </p>
      {data.length === 0 ? (
        <p role="status">{t.empty}</p>
      ) : (
        <ul className="space-y-3">
          {data.map((p) => (
            <li key={p.id} className="rounded border border-slate-700 p-3">
              <Link href={`/protocols/${p.id}`} className="text-lg font-semibold underline">
                {p.title}
              </Link>
              <ul className="mt-1 text-sm">
                <li>
                  {t.state} {wordOf(p.state, states, p.state)}
                </li>
                <li>
                  {t.origin} {wordOf(p.origin, origins, p.origin)}
                </li>
                <li>
                  {t.level} {wordOf(p.level, levels, t.levelNone)}
                </li>
              </ul>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}

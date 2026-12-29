// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ProblemView, protocolIdFromPath, useLoaded } from "@/components/ProtocolBits";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { protocolStrings, type ProtocolStrings } from "@/lib/i18n";
import { fetchDiff, type Diff } from "@/lib/protocols";

interface Target {
  id: string;
  from: string;
  to: string;
}

function readTarget(): Target {
  const query = new URLSearchParams(window.location.search);
  return {
    id: protocolIdFromPath(window.location.pathname),
    from: query.get("from") ?? "",
    to: query.get("to") ?? "",
  };
}

function shown(value: unknown, t: ProtocolStrings): string {
  if (value === null || value === undefined || value === "") return t.emptyValue;
  return typeof value === "string" ? value : JSON.stringify(value);
}

function DiffBody({ diff, t }: { diff: Diff; t: ProtocolStrings }) {
  const facets: [keyof Diff["facets"], string][] = [
    ["interventions", t.facetInterventions],
    ["doses", t.facetDoses],
    ["cycles", t.facetCycles],
    ["measures", t.facetMeasures],
  ];
  return (
    <>
      <p>{t.diffIntro}</p>
      {facets.map(([key, label]) => {
        const facet = diff.facets[key];
        return (
          <section key={key} className="space-y-2">
            <h2 id={`facet-${key}`} className="text-xl font-semibold">
              {label}
            </h2>
            {facet.changed ? (
              <pre
                className="overflow-x-auto whitespace-pre-wrap break-words rounded border border-slate-700 p-3 text-sm"
                tabIndex={0}
                role="region"
                aria-labelledby={`facet-${key}`}
                data-testid={`unified-${key}`}
              >
                {facet.unified.join("\n")}
              </pre>
            ) : (
              <p>{t.facetUnchanged}</p>
            )}
          </section>
        );
      })}
      <section aria-labelledby="changes-heading" className="space-y-2">
        <h2 id="changes-heading" className="text-xl font-semibold">
          {t.changesHeading}
        </h2>
        {diff.changes.length === 0 ? (
          <p>{t.noChanges}</p>
        ) : (
          <ul className="list-disc space-y-1 pl-6">
            {diff.changes.map((c, i) => (
              <li key={i} className="break-words">
                {t.fieldChange
                  .replace("{field}", c.field)
                  .replace("{old}", shown(c.old, t))
                  .replace("{new}", shown(c.new, t))}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

export function ProtocolDiff() {
  // The static export has one shell page; the id and versions come from the URL.
  const [target, setTarget] = useState<Target | null>(null);
  useEffect(() => setTarget(readTarget()), []);
  const t = protocolStrings[useBrowserLocale()];
  useDocumentTitle(t.titleDiff);
  const missing = target !== null && (target.from === "" || target.to === "");
  const key = target && !missing ? `${target.id}:${target.from}:${target.to}` : null;
  const result = useLoaded(key, () =>
    target ? fetchDiff(target.id, target.from, target.to) : Promise.reject(new Error("no target")),
  );

  const back = target
    ? { href: `/protocols/${encodeURIComponent(target.id)}`, label: t.backToProtocol }
    : { href: "/protocols", label: t.backToList };
  if (missing) {
    return (
      <main lang={t.lang} className="mx-auto max-w-3xl space-y-4 p-4 sm:p-8">
        <div role="alert">
          <h1 className="text-2xl font-bold">{t.diffMissingQuery}</h1>
        </div>
        <p>
          <Link href={back.href} className="underline">
            {back.label}
          </Link>
        </p>
      </main>
    );
  }
  if (result.load !== "ok" || !result.data || !target) {
    const load = result.load === "ok" ? "error" : result.load;
    return <ProblemView load={load} detail={result.detail} t={t} back={back} notFoundText={t.diffNotFound} />;
  }
  const title = t.diffTitle.replace("{from}", String(result.data.from)).replace("{to}", String(result.data.to));
  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-6 p-4 sm:p-8">
      <h1 className="text-2xl font-bold">{title}</h1>
      <DiffBody diff={result.data} t={t} />
      <p>
        <Link href={back.href} className="underline">
          {back.label}
        </Link>
      </p>
    </main>
  );
}

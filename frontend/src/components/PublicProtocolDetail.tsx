// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { wordOf } from "@/components/ProtocolBits";
import { LevelLabel, OriginWord, PublicProblem, usePublicLoaded } from "@/components/PublicProtocolBits";
import { PublicProtocolFork } from "@/components/PublicProtocolFork";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { libraryStrings, protocolStrings, type LibraryStrings, type ProtocolStrings } from "@/lib/i18n";
import type { Measure } from "@/lib/protocols";
import {
  fetchPublicProtocol,
  libraryHref,
  type PublicIntervention,
  type PublicProtocol,
} from "@/lib/public-protocols";

function InterventionsTable({ rows, t, l }: { rows: PublicIntervention[]; t: ProtocolStrings; l: LibraryStrings }) {
  const basis = { absolute: t.basisAbsolute, per_body_weight: t.basisPerBodyWeight };
  const provenance = { "human-derived": t.provenanceHuman, "animal-derived": t.provenanceAnimal };
  const given = (v: string | undefined) => (v === undefined || v === "" ? t.notGiven : v);
  const caption = l.interventionsCaption;
  return (
    <div className="overflow-x-auto" role="region" aria-label={caption} tabIndex={0}>
      <table className="w-full border-collapse text-left text-sm">
        <caption className="pb-2 text-left font-semibold">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">{t.colName}</th>
            <th scope="col">{t.colAmount}</th>
            <th scope="col">{t.colUnit}</th>
            <th scope="col">{t.colSchedule}</th>
            <th scope="col">{t.colRoute}</th>
            <th scope="col">{t.colBasis}</th>
            <th scope="col">{t.colProvenance}</th>
            <th scope="col">{t.colFormulation}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t align-top">
              <th scope="row">{r.name}</th>
              <td>{given(r.amount)}</td>
              <td>{given(r.unit)}</td>
              <td>{given(r.schedule)}</td>
              <td>{given(r.route)}</td>
              <td>{wordOf(r.basis ?? "", basis, t.notGiven)}</td>
              <td>
                {wordOf(r.provenance ?? "", provenance, t.notGiven)}
                {r.provenance_source ? ` (${r.provenance_source})` : ""}
              </td>
              <td>{given(r.formulation)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MeasuresTable({ rows, t, l }: { rows: Measure[]; t: ProtocolStrings; l: LibraryStrings }) {
  const purposes = { efficacy: t.purposeEfficacy, safety: t.purposeSafety, baseline: t.purposeBaseline };
  return (
    <div className="overflow-x-auto" role="region" aria-label={l.measuresCaption} tabIndex={0}>
      <table className="w-full border-collapse text-left text-sm">
        <caption className="pb-2 text-left font-semibold">{l.measuresCaption}</caption>
        <thead>
          <tr>
            <th scope="col">{l.colLoinc}</th>
            <th scope="col">{l.colPurpose}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((m, i) => (
            <tr key={i} className="border-t align-top">
              <th scope="row">{m.loinc_code}</th>
              <td>{wordOf(m.purpose, purposes, m.purpose)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Lineage({ p, l }: { p: PublicProtocol; l: LibraryStrings }) {
  if (p.forked_from === null) return <p>{l.notForked}</p>;
  const text = l.forkedFrom
    .replace("{id}", String(p.forked_from.protocol))
    .replace("{version}", String(p.forked_from.version));
  // A full load: this page reads its id once, so a client move to another id would keep the old one.
  return (
    <p>
      <a href={libraryHref(p.forked_from.protocol)} className="inline-flex min-h-11 items-center underline">
        {text}
      </a>
    </p>
  );
}

function Content({ p, t, l }: { p: PublicProtocol; t: ProtocolStrings; l: LibraryStrings }) {
  return (
    <>
      <h1 className="text-2xl font-bold">{p.title}</h1>
      <ul className="space-y-1">
        <li>
          <OriginWord origin={p.origin} t={t} />
        </li>
        <li>
          <LevelLabel level={p.level} l={l} />
        </li>
        <li>{l.publishedVersion.replace("{n}", String(p.published_version))}</li>
      </ul>
      <p className="text-sm">{l.levelNote}</p>
      <Lineage p={p} l={l} />
      <p>{l.publicOnly}</p>

      <section aria-labelledby="goals-heading" className="space-y-2">
        <h2 id="goals-heading" className="text-xl font-semibold">
          {l.goalsHeading}
        </h2>
        {p.goals.length === 0 ? (
          <p>{l.noGoals}</p>
        ) : (
          <ul className="list-disc pl-6">
            {p.goals.map((g, i) => (
              <li key={i}>{g}</li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="items-heading" className="space-y-3">
        <h2 id="items-heading" className="text-xl font-semibold">
          {t.interventionsHeading}
        </h2>
        {p.interventions.length === 0 ? (
          <p>{t.noInterventions}</p>
        ) : (
          <InterventionsTable rows={p.interventions} t={t} l={l} />
        )}
        <p>{t.asEntered}</p>
        <h3 className="text-lg font-semibold">{t.measuresHeading}</h3>
        {p.measures.length === 0 ? <p>{l.noMeasures}</p> : <MeasuresTable rows={p.measures} t={t} l={l} />}
        <h3 className="text-lg font-semibold">{t.cyclesHeading}</h3>
        {p.cycles.length === 0 ? (
          <p>{t.noCycles}</p>
        ) : (
          <ul className="list-disc pl-6">
            {p.cycles.map((c, i) => (
              <li key={i}>
                {t.cycleLine
                  .replace("{label}", c.label)
                  .replace("{on}", String(c.on_days))
                  .replace("{off}", String(c.off_days))}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

/** One published protocol at /library/protocol?id=<id>; the id is read after hydration. */
export function PublicProtocolDetail() {
  const [id, setId] = useState<string | null>(null);
  useEffect(() => setId(new URLSearchParams(window.location.search).get("id") ?? ""), []);
  const locale = useBrowserLocale();
  const l = libraryStrings[locale];
  const t = protocolStrings[locale];
  useDocumentTitle(l.titleDetail);
  const protocol = usePublicLoaded(id === "" ? null : id, () => fetchPublicProtocol(id ?? ""));

  if (id === "") return <PublicProblem load="missingId" l={l} heading={l.listTitle} />;
  if (protocol.load !== "ok" || !protocol.data) {
    return <PublicProblem load={protocol.load === "ok" ? "error" : protocol.load} l={l} heading={l.listTitle} />;
  }
  return (
    <main lang={l.lang} className="mx-auto max-w-5xl space-y-6 p-4 pb-20 sm:p-8">
      <Content p={protocol.data} t={t} l={l} />
      <PublicProtocolFork id={String(protocol.data.id)} l={l} />
      <p>
        <Link href="/library" className="inline-flex min-h-11 items-center underline">
          {l.backToLibrary}
        </Link>
      </p>
    </main>
  );
}

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ProtocolActions } from "@/components/ProtocolActions";
import { ProtocolDraftEdit } from "@/components/ProtocolDraftEdit";
import { ProtocolStateChange } from "@/components/ProtocolStateChange";
import { ProtocolVersionedEdit } from "@/components/ProtocolVersionedEdit";
import {
  levelWords,
  originWords,
  ProblemView,
  protocolIdFromPath,
  stateWords,
  useLoaded,
  wordOf,
} from "@/components/ProtocolBits";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { protocolStrings, type ProtocolStrings } from "@/lib/i18n";
import {
  fetchProtocol,
  fetchVersions,
  type Intervention,
  type Protocol,
  type ProtocolVersion,
} from "@/lib/protocols";

function InterventionsTable({ rows, t }: { rows: Intervention[]; t: ProtocolStrings }) {
  const basis = { absolute: t.basisAbsolute, per_body_weight: t.basisPerBodyWeight };
  const provenance = { "human-derived": t.provenanceHuman, "animal-derived": t.provenanceAnimal };
  const given = (v: string) => (v === "" ? t.notGiven : v);
  return (
    <div className="overflow-x-auto" role="region" aria-label={t.interventionsCaption} tabIndex={0}>
      <table className="w-full border-collapse text-left text-sm">
        <caption className="pb-2 text-left font-semibold">{t.interventionsCaption}</caption>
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
              <td>{wordOf(r.basis, basis, t.notGiven)}</td>
              <td>
                {wordOf(r.provenance, provenance, t.notGiven)}
                {r.provenance_source !== "" && ` (${r.provenance_source})`}
              </td>
              <td>{given(r.formulation)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function History({ id, versions, t }: { id: string; versions: ProtocolVersion[]; t: ProtocolStrings }) {
  const origins = originWords(t);
  const levels = levelWords(t);
  if (versions.length === 0) return <p>{t.noHistory}</p>;
  return (
    <div className="overflow-x-auto" role="region" aria-label={t.historyCaption} tabIndex={0}>
      <table className="w-full border-collapse text-left text-sm">
        <caption className="pb-2 text-left font-semibold">{t.historyCaption}</caption>
        <thead>
          <tr>
            <th scope="col">{t.colVersion}</th>
            <th scope="col">{t.colDate}</th>
            <th scope="col">{t.origin}</th>
            <th scope="col">{t.level}</th>
            <th scope="col">{t.colReason}</th>
            <th scope="col">{t.colCompare}</th>
          </tr>
        </thead>
        <tbody>
          {versions.map((v, i) => {
            const before = versions[i - 1];
            const label = before
              ? t.compareWithPrevious
                  .replace("{from}", String(before.number))
                  .replace("{to}", String(v.number))
              : "";
            return (
              <tr key={v.number} className="border-t align-top">
                <th scope="row">{v.number}</th>
                <td>{v.created_at}</td>
                <td>{wordOf(v.origin, origins, v.origin)}</td>
                <td>{wordOf(v.level, levels, t.levelNone)}</td>
                <td>{v.reason}</td>
                <td>
                  {before && (
                    <Link
                      href={`/protocols/${encodeURIComponent(id)}/diff?from=${before.number}&to=${v.number}`}
                      className="underline"
                    >
                      {label}
                    </Link>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function ProtocolDetail() {
  // The static export has one shell page for every id; read it after hydration.
  const [id, setId] = useState<string | null>(null);
  useEffect(() => setId(protocolIdFromPath(window.location.pathname)), []);
  const locale = useBrowserLocale();
  const t = protocolStrings[locale];
  useDocumentTitle(t.titleDetail);
  const protocol = useLoaded(id, () => fetchProtocol(id ?? ""));
  const versions = useLoaded(id, () => fetchVersions(id ?? ""));
  // The draft as last saved from the edit form; it replaces what was loaded.
  const [saved, setSaved] = useState<Protocol | null>(null);
  // Versions created from this page; they are shown after the ones loaded.
  const [added, setAdded] = useState<ProtocolVersion[]>([]);
  const onSaved = (next: Protocol) => {
    setSaved(next);
    const made = next.version;
    if (made) setAdded((now) => [...now.filter((v) => v.number !== made.number), made]);
  };

  const back = { href: "/protocols", label: t.backToList };
  if (protocol.load !== "ok" || !protocol.data) {
    const load = protocol.load === "ok" ? "error" : protocol.load;
    return <ProblemView load={load} detail={protocol.detail} t={t} back={back} />;
  }
  const p = saved ?? protocol.data;
  const origins = originWords(t);
  return (
    <main lang={t.lang} className="mx-auto max-w-5xl space-y-6 p-4 sm:p-8">
      <h1 className="text-2xl font-bold">{p.title}</h1>
      <ul className="space-y-1">
        <li>
          {t.state} {wordOf(p.state, stateWords(t), p.state)}
        </li>
        <li>
          {t.origin} {wordOf(p.origin, origins, p.origin)}
        </li>
        <li>
          {t.level} {wordOf(p.level, levelWords(t), t.levelNone)}
        </li>
        <li>
          {t.trackedSince} {p.tracked_since}
        </li>
        <li>
          {t.inEffectSince} {p.in_effect_since ?? t.notGiven}
        </li>
        <li>
          {t.history} {wordOf(p.history, { analytic: t.historyAnalytic, synthesized: t.historySynthesized }, p.history)}
        </li>
        {p.lineage_note !== "" && (
          <li>
            {t.lineageNote} {p.lineage_note}
          </li>
        )}
      </ul>
      {/* Always mounted, so a list that appears after a draft save is announced. */}
      <div role="status" aria-live="polite">
        {p.missing && p.missing.length > 0 && (
          <>
            <p>{t.stillMissing}</p>
            <ul className="list-disc pl-6">
              {p.missing.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          </>
        )}
      </div>

      <section aria-labelledby="current-heading" className="space-y-3">
        <h2 id="current-heading" className="text-xl font-semibold">
          {t.currentHeading}
        </h2>
        <p>
          {p.latest_version === null
            ? t.noVersion
            : t.currentVersion.replace("{n}", String(p.latest_version))}
        </p>
        {p.interventions.length === 0 ? (
          <p>{t.noInterventions}</p>
        ) : (
          <InterventionsTable rows={p.interventions} t={t} />
        )}
        <p>{t.asEntered}</p>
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

      <section aria-labelledby="history-heading" className="space-y-3">
        <h2 id="history-heading" className="text-xl font-semibold">
          {t.historyHeading}
        </h2>
        {versions.load === "ok" && versions.data ? (
          <History
            id={String(p.id)}
            versions={[...versions.data, ...added.filter((a) => !versions.data?.some((v) => v.number === a.number))]}
            t={t}
          />
        ) : (
          <p role={versions.load === "loading" ? undefined : "alert"}>
            {versions.load === "loading" ? t.loading : t.genericError}
          </p>
        )}
      </section>

      <ProtocolDraftEdit protocol={p} t={t} onSaved={onSaved} />

      <ProtocolStateChange protocol={p} t={t} onSaved={onSaved} />

      <ProtocolVersionedEdit key={p.state === "draft" ? "draft" : "live"} protocol={p} t={t} onSaved={onSaved} />

      <ProtocolActions id={String(p.id)} protocol={p} t={t} />

      <p>
        <Link href="/protocols" className="underline">
          {t.backToList}
        </Link>
      </p>
    </main>
  );
}

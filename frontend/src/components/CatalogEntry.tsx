// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Frame, Problem, useCatalog } from "@/components/CatalogBits";
import { SourceText } from "@/components/SourceText";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import {
  entryHref,
  LEVELS,
  slugFromPath,
  systemName,
  versionNumber,
  type Entry,
  type EntryCode,
  type Finding,
  type Side,
  type VersionList,
} from "@/lib/catalog";
import { catalogStrings, fill, type CatalogStrings } from "@/lib/catalog-strings";

const MEASURE = "monitoring-protocol-defining-success";
// Shown in their own part of the page, from the same text.
const SHOWN_ABOVE = [MEASURE, "conclusion", "expected-benefits", "potential-risks-side-effects"];
const summary = "min-h-11 cursor-pointer py-2 font-semibold";
const link = "inline-flex min-h-11 items-center underline";

function FindingItem({ f, s }: { f: Finding; s: CatalogStrings }) {
  return (
    <details className="rounded border border-slate-700 px-3">
      <summary className={summary}>
        <span lang="en">{f.title}</span>
        {f.conflicted && <span className="font-normal"> · {s.conflicted}</span>}
        {f.not_central_to && (
          <span className="font-normal"> · {fill(s.notCentral, { goal: f.not_central_to })}</span>
        )}
      </summary>
      <div className="pb-3">
        <SourceText text={f.text} label={f.title} />
      </div>
    </details>
  );
}

function Findings({ entry, side, s }: { entry: Entry; side: Side; s: CatalogStrings }) {
  const heading = side === "benefit" ? s.benefits : s.risks;
  return (
    <section aria-labelledby={`catalog-${side}`} className="space-y-3">
      <h2 id={`catalog-${side}`} className="text-xl font-semibold">
        {heading}
      </h2>
      {LEVELS.map((level) => {
        const rows = entry.findings.filter((f) => f.side === side && f.level === level);
        return (
          <div key={level} className="space-y-2">
            <h3 className="font-semibold">
              {s.levels[level]} ({rows.length})
            </h3>
            {rows.length === 0 ? (
              <p className="text-sm">{s.noneAtLevel}</p>
            ) : (
              rows.map((f, i) => <FindingItem key={i} f={f} s={s} />)
            )}
          </div>
        );
      })}
    </section>
  );
}

function CodeItem({ c, s }: { c: EntryCode; s: CatalogStrings }) {
  return (
    <li className="break-words rounded border border-slate-700 p-3">
      <p>
        <strong>{systemName(c.system)}:</strong> {c.code}
      </p>
      <p>
        {s.codeSource}:{" "}
        {/^https:\/\/\S+$/.test(c.source) ? (
          <a href={c.source} rel="noopener noreferrer" className={`${link} break-all`}>
            {c.source}
          </a>
        ) : (
          c.source
        )}
      </p>
      <p>{fill(s.codeFetched, { date: c.fetched_on })}</p>
      {c.provisional && <p className="font-semibold">{s.codeProvisional}</p>}
    </li>
  );
}

function Codes({ entry, s }: { entry: Entry; s: CatalogStrings }) {
  return (
    <section aria-labelledby="catalog-codes" className="space-y-2">
      <h2 id="catalog-codes" className="text-xl font-semibold">
        {s.codes}
      </h2>
      {!entry.is_current && <p className="text-sm">{s.codesToday}</p>}
      {entry.no_single_compound && <p>{s.noCompound}</p>}
      {entry.codes.length === 0 && !entry.no_single_compound && <p>{s.noCodes}</p>}
      {entry.codes.length > 0 && (
        <ul className="space-y-2 text-sm">
          {entry.codes.map((c) => (
            <CodeItem key={`${c.system} ${c.code}`} c={c} s={s} />
          ))}
        </ul>
      )}
    </section>
  );
}

function History({ entry, s }: { entry: Entry; s: CatalogStrings }) {
  const { load, data } = useCatalog<VersionList>(`entries/${encodeURIComponent(entry.slug)}/versions/`);
  return (
    <section aria-labelledby="catalog-history" className="space-y-2">
      <h2 id="catalog-history" className="text-xl font-semibold">
        {s.history}
      </h2>
      <p className="text-sm">{s.historyIntro}</p>
      {load === "loading" && <p role="status">{s.loading}</p>}
      {load !== "loading" && !data && <p role="alert">{s.historyError}</p>}
      {data && (
        <ul>
          {data.versions.map((v) => (
            <li key={v.version}>
              <Link
                href={v.is_current ? entryHref(entry.slug) : `${entryHref(entry.slug)}?version=${v.version}`}
                aria-current={v.version === entry.version ? "page" : undefined}
                className={link}
              >
                {fill(s.historyLine, { n: v.version, date: v.modified_on, loaded: v.loaded_at.slice(0, 10) })}
              </Link>
              {v.is_current && ` · ${s.historyCurrent}`}
              {v.version === entry.version && ` · ${s.historyShown}`}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function EntryBody({ entry, s }: { entry: Entry; s: CatalogStrings }) {
  const measure = entry.sections.find((x) => x.key === MEASURE);
  const rest = entry.sections.filter((x) => !SHOWN_ABOVE.includes(x.key));
  return (
    <>
      {!entry.is_current && (
        <div role="note" className="rounded border-2 border-current p-3">
          <p className="font-semibold">{fill(s.oldVersion, { date: entry.modified_on })}</p>
          <Link href={entryHref(entry.slug)} className={link}>
            {s.openCurrent}
          </Link>
        </div>
      )}
      <p>
        {s.kinds[entry.kind]} ·{" "}
        <Link href={`/catalog?category=${encodeURIComponent(entry.category.key)}`} className="underline">
          {entry.category.name}
        </Link>
      </p>
      <aside className="space-y-1 rounded border-2 border-dashed border-current p-3 text-sm">
        <p>
          {fill(s.sourceLine, {
            source: entry.source.name,
            publisher: entry.source.publisher,
            licence: entry.source.licence,
            date: entry.reviewed_on,
          })}
        </p>
        <p>
          {s.aiNote} {s.sourceText}
        </p>
        <p>
          <a href={entry.url} rel="noopener noreferrer" className="inline-flex min-h-11 items-center underline">
            {s.original}
          </a>
        </p>
      </aside>
      {entry.state === "withdrawn" && (
        <p role="note">
          {fill(s.withdrawn, { source: entry.source.name })} {entry.is_current && s.withdrawnLast}
        </p>
      )}
      {entry.other_names.length > 0 && (
        <p className="break-words">
          <strong>{s.otherNames}:</strong>{" "}
          {entry.other_names.map((n) => (n.ambiguous ? `${n.name} (${s.ambiguous})` : n.name)).join(", ")}
        </p>
      )}
      <Codes entry={entry} s={s} />
      {entry.substance !== null && entry.state === "live" && (
        <div>
          <Link
            href={`/protocols/new?entry=${encodeURIComponent(entry.slug)}`}
            aria-describedby="catalog-add-note"
            className="inline-flex min-h-11 items-center rounded border border-current px-4 py-2 font-semibold"
          >
            {s.addToProtocol}
          </Link>
          <p id="catalog-add-note" className="text-sm">
            {s.addToProtocolNote}
          </p>
        </div>
      )}
      <section aria-labelledby="catalog-conclusion" className="space-y-2">
        <h2 id="catalog-conclusion" className="text-xl font-semibold">
          {s.conclusion}
        </h2>
        <SourceText text={entry.conclusion} label={s.conclusion} />
      </section>
      {entry.structure_ok ? (
        <>
          <p className="text-sm">{fill(s.levelNote, { source: entry.source.name })}</p>
          <Findings entry={entry} side="benefit" s={s} />
          <Findings entry={entry} side="risk" s={s} />
        </>
      ) : (
        <p role="note">{s.unknownShape}</p>
      )}
      {measure && (
        <section aria-labelledby="catalog-measure" className="space-y-2">
          <h2 id="catalog-measure" className="text-xl font-semibold">
            {s.measure}
          </h2>
          <p className="text-sm">{s.measureNote}</p>
          <SourceText text={measure.text} label={s.measure} />
        </section>
      )}
      <section aria-labelledby="catalog-sections" className="space-y-2">
        <h2 id="catalog-sections" className="text-xl font-semibold">
          {s.sections}
        </h2>
        {rest.map((x) => (
          <details key={x.key} id={x.key} open={!entry.structure_ok} className="rounded border border-slate-700 px-3">
            <summary lang="en" className={summary}>
              {x.title}
            </summary>
            <div className="pb-3">
              <SourceText text={x.text} label={x.title} />
            </div>
          </details>
        ))}
      </section>
      <details className="rounded border border-slate-700 px-3">
        <summary className={summary}>
          {s.studies} ({entry.citations.length})
        </summary>
        <ol className="list-decimal space-y-2 pb-3 pl-6">
          {entry.citations.map((c, i) => (
            <li key={i}>
              <a lang="en" href={c.url} rel="noopener noreferrer" className="break-words underline">
                {c.label}
              </a>{" "}
              ·{" "}
              <Link href={`/catalog/studies?id=${c.study}`} className="underline" aria-label={`${s.whoCites}: ${c.label}`}>
                {s.whoCites}
              </Link>
            </li>
          ))}
        </ol>
      </details>
      <History entry={entry} s={s} />
    </>
  );
}

/** One version of one entry; `path` null waits for the address. */
function EntryPage({ path, s }: { path: string | null; s: CatalogStrings }) {
  const { load, data } = useCatalog<Entry>(path);
  const title = data?.name ?? s.title;
  useDocumentTitle(`${title} — biohack.it`);
  return (
    <Frame s={s} title={title}>
      {load === "ok" && data ? <EntryBody entry={data} s={s} /> : <Problem load={load} s={s} />}
    </Frame>
  );
}

/** The current version, or the one that `?version=` names. */
export function CatalogEntry() {
  const s = catalogStrings[useBrowserLocale()];
  const wanted = useSearchParams().get("version");
  const [slug, setSlug] = useState<string | null>(null);
  useEffect(() => setSlug(slugFromPath(window.location.pathname)), []);
  const number = wanted === null ? null : versionNumber(wanted);
  if (wanted !== null && number === null) {
    return (
      <Frame s={s} title={s.title}>
        <Problem load="notFound" s={s} />
      </Frame>
    );
  }
  const entry = slug === null ? null : `entries/${encodeURIComponent(slug)}/`;
  const path = entry && number !== null ? `${entry}versions/${number}/` : entry;
  // The key drops the text of the version shown before.
  return <EntryPage key={path} path={path} s={s} />;
}

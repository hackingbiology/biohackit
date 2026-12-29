// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import { useSearchParams } from "next/navigation";
import { control, EntryLink, Frame, Pager, Problem, SearchForm, SourceCredit, useCatalog } from "@/components/CatalogBits";
import { SourceText } from "@/components/SourceText";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { LEVELS, query, type FindingLine, type MarkerLine, type Page, type Study } from "@/lib/catalog";
import { catalogStrings, fill } from "@/lib/catalog-strings";

/** From an effect to the interventions that report it. */
export function CatalogEffects() {
  const s = catalogStrings[useBrowserLocale()];
  const params = useSearchParams();
  useDocumentTitle(`${s.effectsTitle} — biohack.it`);
  const { load, data } = useCatalog<Page<FindingLine>>(
    `findings/${query(params, ["q", "side", "level", "page"])}`,
  );
  const side = params.get("side") ?? "";
  const level = params.get("level") ?? "";
  return (
    <Frame s={s} title={s.effectsTitle}>
      <p>{s.effectsIntro}</p>
      <SearchForm action="/catalog/effects" id="effects-q" value={params.get("q") ?? ""} label={s.search} s={s}>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="space-y-1">
            <span className="font-semibold">{s.side}</span>
            <select key={side} name="side" defaultValue={side} className={control}>
              <option value="">{s.any}</option>
              <option value="benefit">{s.benefits}</option>
              <option value="risk">{s.risks}</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="font-semibold">{s.level}</span>
            <select key={level} name="level" defaultValue={level} className={control}>
              <option value="">{s.any}</option>
              {LEVELS.map((l) => (
                <option key={l} value={l}>
                  {s.levels[l]}
                </option>
              ))}
            </select>
          </label>
        </div>
      </SearchForm>
      {load !== "ok" || !data ? (
        <Problem load={load} s={s} />
      ) : (
        <>
          <p role="status">{data.count === 0 ? s.noMatch : fill(s.found, { n: data.count })}</p>
          <ul className="space-y-3">
            {data.results.map((f, i) => (
              <li key={i} className="rounded border border-slate-700 p-3">
                <p lang="en" className="font-semibold">
                  {f.title}
                </p>
                <EntryLink entry={f.entry} />
                <p className="text-sm">
                  {f.side === "benefit" ? s.benefits : s.risks} · {s.level}: {s.levels[f.level]}
                  {f.conflicted && ` · ${s.conflicted}`}
                  {f.not_central_to && ` · ${fill(s.notCentral, { goal: f.not_central_to })}`}
                </p>
              </li>
            ))}
          </ul>
          <Pager
            page={data}
            s={s}
            href={(n) => `/catalog/effects${query(params, ["q", "side", "level", "page"], { page: String(n) })}`}
          />
          <SourceCredit sources={data.sources} s={s} />
        </>
      )}
    </Frame>
  );
}

/** From a test to the interventions that name it. */
export function CatalogMarkers() {
  const s = catalogStrings[useBrowserLocale()];
  const params = useSearchParams();
  useDocumentTitle(`${s.markersTitle} — biohack.it`);
  const { load, data } = useCatalog<Page<MarkerLine>>(`markers/${query(params, ["q", "page"])}`);
  return (
    <Frame s={s} title={s.markersTitle}>
      <p>{s.markersIntro}</p>
      <SearchForm action="/catalog/markers" id="markers-q" value={params.get("q") ?? ""} label={s.search} s={s} />
      {load !== "ok" || !data ? (
        <Problem load={load} s={s} />
      ) : (
        <>
          <p role="status">{data.count === 0 ? s.noMatch : fill(s.found, { n: data.count })}</p>
          <ul className="space-y-3">
            {data.results.map((m, i) => (
              <li key={i} className="space-y-1 rounded border border-slate-700 p-3">
                <p lang="en" className="font-semibold">
                  {m.marker}
                </p>
                <EntryLink entry={m.entry} />
                <p className="text-sm font-semibold">{s.why}</p>
                <SourceText text={m.why} label={m.marker} />
                <p className="text-sm font-semibold">{s.range}</p>
                <SourceText text={m.range} label={m.marker} />
              </li>
            ))}
          </ul>
          <Pager
            page={data}
            s={s}
            href={(n) => `/catalog/markers${query(params, ["q", "page"], { page: String(n) })}`}
          />
          <SourceCredit sources={data.sources} s={s} />
        </>
      )}
    </Frame>
  );
}

/** From a study to every entry that cites it. */
export function CatalogStudy() {
  const s = catalogStrings[useBrowserLocale()];
  const id = /^\d+$/.exec(useSearchParams().get("id") ?? "")?.[0] ?? "0";
  const { load, data } = useCatalog<Study>(`studies/${id}/`);
  const title = data?.pmid ? `${s.studyTitle}: PubMed ${data.pmid}` : s.studyTitle;
  useDocumentTitle(`${title} — biohack.it`);
  return (
    <Frame s={s} title={title}>
      {load !== "ok" || !data ? (
        <Problem load={load} s={s} />
      ) : (
        <>
          <p>
            <a href={data.url} rel="noopener noreferrer" className="inline-flex min-h-11 items-center underline">
              {s.openStudy}
            </a>
          </p>
          <p>{s.studyIntro}</p>
          <ul className="space-y-2">
            {data.entries.map((e, i) => (
              <li key={i}>
                <EntryLink entry={e.entry} />
                <p lang="en" className="text-sm">
                  {e.label}
                </p>
              </li>
            ))}
          </ul>
          <SourceCredit sources={data.sources} s={s} />
        </>
      )}
    </Frame>
  );
}

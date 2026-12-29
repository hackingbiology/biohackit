// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { EntryLink, Frame, Pager, Problem, SearchForm, SourceCredit, useCatalog } from "@/components/CatalogBits";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { firstSentence, LEVELS, query, type EntryLine, type Overview, type Page, type Side } from "@/lib/catalog";
import { catalogStrings, fill, type CatalogStrings } from "@/lib/catalog-strings";

function Counts({ entry, side, s }: { entry: EntryLine; side: Side; s: CatalogStrings }) {
  const parts = LEVELS.filter((l) => entry.finding_counts[side][l] > 0).map(
    (l) => `${s.levels[l]} ${entry.finding_counts[side][l]}`,
  );
  return (
    <li>
      {side === "benefit" ? s.benefits : s.risks}: {parts.join(", ") || s.none}
    </li>
  );
}

function Results({ path, params, s }: { path: string; params: URLSearchParams; s: CatalogStrings }) {
  const { load, data } = useCatalog<Page<EntryLine>>(path);
  if (load !== "ok" || !data) return <Problem load={load} s={s} />;
  return (
    <>
      <p role="status">{data.count === 0 ? s.noMatch : fill(s.found, { n: data.count })}</p>
      <ul className="space-y-3">
        {data.results.map((e) => (
          <li key={e.slug} className="rounded border border-slate-700 p-3">
            <EntryLink entry={e} />
            <p className="text-sm">
              {s.kinds[e.kind]} · {e.category.name}
            </p>
            <p lang="en" className="my-2">
              {firstSentence(e.conclusion)}
            </p>
            <ul className="text-sm">
              <Counts entry={e} side="benefit" s={s} />
              <Counts entry={e} side="risk" s={s} />
              <li>{fill(s.reviewed, { date: e.reviewed_on })}</li>
            </ul>
          </li>
        ))}
      </ul>
      <Pager
        page={data}
        s={s}
        href={(n) => `/catalog${query(params, ["q", "category", "all", "page"], { page: String(n) })}`}
      />
    </>
  );
}

/** The first page of the catalog; with a search, a category or `all`, the list of entries. */
export function CatalogBrowse() {
  const s = catalogStrings[useBrowserLocale()];
  const params = useSearchParams();
  const { load, data } = useCatalog<Overview>("");
  const listing = ["q", "category", "all"].some((k) => params.get(k));
  const category = data?.categories.find((c) => c.key === params.get("category"));
  const heading = category?.name ?? s.title;
  useDocumentTitle(`${heading} — biohack.it`);
  const listPath = `entries/${query(params, ["q", "category", "page"])}`;

  return (
    <Frame s={s} title={heading}>
      <p>{category ? <span lang="en">{category.description}</span> : s.intro}</p>
      <SearchForm action="/catalog" id="catalog-q" value={params.get("q") ?? ""} label={s.search} hint={s.searchHint} s={s} />
      {listing && <Results key={listPath} path={listPath} params={params} s={s} />}
      {load !== "ok" || !data ? (
        !listing && <Problem load={load} s={s} />
      ) : data.loaded_at === null ? (
        <p role="status">{s.empty}</p>
      ) : (
        <>
          {!listing && (
            <>
              <h2 className="text-xl font-semibold">{s.categories}</h2>
              <ul className="grid gap-3 sm:grid-cols-2">
                {data.categories
                  .filter((c) => c.count > 0)
                  .map((c) => (
                    <li key={c.key} className="rounded border border-slate-700 p-3">
                      <Link
                        href={`/catalog?category=${encodeURIComponent(c.key)}`}
                        className="inline-flex min-h-11 items-center font-semibold underline"
                      >
                        {c.name} ({c.count})
                      </Link>
                      <p lang="en" className="text-sm">
                        {c.description}
                      </p>
                    </li>
                  ))}
              </ul>
              <p>
                <Link href="/catalog?all=1" className="inline-flex min-h-11 items-center underline">
                  {s.all} ({data.entries})
                </Link>
              </p>
              <h2 className="text-xl font-semibold">{s.latest}</h2>
              <ul>
                {data.latest.map((e) => (
                  <li key={e.slug}>
                    <EntryLink entry={e} /> <span className="text-sm">{e.modified_on}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
          <SourceCredit sources={data.sources} s={s} />
        </>
      )}
    </Frame>
  );
}

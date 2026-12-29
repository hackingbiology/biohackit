// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { usePublicLoaded, type PublicLoad } from "@/components/PublicProtocolBits";
import { entryHref, fetchCatalog, type EntryRef, type Page, type Source } from "@/lib/catalog";
import { fill, type CatalogStrings } from "@/lib/catalog-strings";

export const control = "min-h-11 w-full rounded border border-slate-500 bg-transparent px-3 py-2";
export const button = "min-h-11 rounded border border-current px-4 py-2 font-semibold";
const link = "inline-flex min-h-11 items-center underline";

/** `path` null waits: the address is read after hydration. */
export function useCatalog<T>(path: string | null) {
  return usePublicLoaded<T>(path, () => fetchCatalog<T>(path ?? ""));
}

export function Frame({ s, title, children }: { s: CatalogStrings; title: string; children: ReactNode }) {
  return (
    <main lang={s.lang} className="mx-auto max-w-3xl space-y-5 p-4 pb-20 sm:p-8">
      <h1 className="break-words text-2xl font-bold">{title}</h1>
      {children}
      <nav aria-label={s.linksLabel}>
        <ul className="flex flex-wrap gap-x-5">
          <li>
            <Link href="/catalog" className={link}>
              {s.back}
            </Link>
          </li>
          <li>
            <Link href="/catalog/effects" className={link}>
              {s.effectsTitle}
            </Link>
          </li>
          <li>
            <Link href="/catalog/markers" className={link}>
              {s.markersTitle}
            </Link>
          </li>
        </ul>
      </nav>
    </main>
  );
}

export function Problem({ load, s }: { load: PublicLoad; s: CatalogStrings }) {
  if (load === "loading" || load === "ok") return <p role="status">{s.loading}</p>;
  return <p role="alert">{{ notFound: s.notFound, throttled: s.throttled, error: s.error }[load]}</p>;
}

export function EntryLink({ entry }: { entry: EntryRef }) {
  return (
    <Link href={entryHref(entry.slug)} className="inline-flex min-h-11 items-center font-semibold underline">
      {entry.name}
    </Link>
  );
}

export function SourceCredit({ sources, s }: { sources: Source[]; s: CatalogStrings }) {
  return (
    <p className="text-sm">
      {sources.map((x) => (
        <span key={x.url}>
          <a href={x.url} rel="noopener noreferrer" className="underline">
            {x.name}
          </a>{" "}
          ({x.publisher}),{" "}
          <a href={x.licence_url} rel="noopener noreferrer" className="underline">
            {x.licence}
          </a>
          .{" "}
        </span>
      ))}
      {s.aiNote}
    </p>
  );
}

export function Pager({
  page,
  s,
  href,
}: {
  page: Page<unknown>;
  s: CatalogStrings;
  href: (n: number) => string;
}) {
  if (page.pages < 2) return null;
  return (
    <nav aria-label={fill(s.pageOf, page as unknown as Record<string, number>)} className="flex flex-wrap items-center gap-4">
      {page.page > 1 && (
        <Link href={href(page.page - 1)} className={link}>
          {s.previous}
        </Link>
      )}
      <span>{fill(s.pageOf, { page: page.page, pages: page.pages })}</span>
      {page.page < page.pages && (
        <Link href={href(page.page + 1)} className={link}>
          {s.next}
        </Link>
      )}
    </nav>
  );
}

/** A plain GET form: the search is in the address, so it can be shared and works with "back". */
export function SearchForm({
  action,
  id,
  value,
  label,
  hint,
  s,
  children,
}: {
  action: string;
  id: string;
  value: string;
  label: string;
  hint?: string;
  s: CatalogStrings;
  children?: ReactNode;
}) {
  return (
    <form action={action} method="get" role="search" className="space-y-3">
      <div className="space-y-1">
        <label htmlFor={id} className="font-semibold">
          {label}
        </label>
        <input
          key={value}
          id={id}
          name="q"
          type="search"
          defaultValue={value}
          aria-describedby={hint ? `${id}-hint` : undefined}
          className={control}
        />
        {hint && (
          <p id={`${id}-hint`} className="text-sm">
            {hint}
          </p>
        )}
      </div>
      {children}
      <button type="submit" className={button}>
        {s.searchButton}
      </button>
    </form>
  );
}

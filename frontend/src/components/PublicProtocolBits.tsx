// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { originWords, wordOf } from "@/components/ProtocolBits";
import type { LibraryStrings, ProtocolStrings } from "@/lib/i18n";
import type { Fetched, Level, Origin } from "@/lib/protocols";

export type PublicLoad = "loading" | "ok" | "notFound" | "throttled" | "error";

export interface PublicLoaded<T> {
  load: PublicLoad;
  data: T | null;
}

function loadOf<T>(res: Fetched<T>): PublicLoad {
  if (res.data) return "ok";
  if (res.status === 404) return "notFound";
  if (res.status === 429) return "throttled";
  return "error";
}

/** Runs the read once per `key`; `key` null waits (the id is read from the URL after hydration). */
export function usePublicLoaded<T>(key: string | null, read: () => Promise<Fetched<T>>): PublicLoaded<T> {
  const [state, setState] = useState<PublicLoaded<T>>({ load: "loading", data: null });
  useEffect(() => {
    if (key === null) return;
    let live = true;
    read()
      .then((res) => {
        if (live) setState({ load: loadOf(res), data: res.data });
      })
      .catch(() => {
        if (live) setState({ load: "error", data: null });
      });
    return () => {
      live = false;
    };
    // `read` closes over `key`; re-reading on its identity would loop.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return state;
}

/** Loading, or a plain-language problem with a link back to the library. */
export function PublicProblem({
  load,
  l,
  heading,
}: {
  load: Exclude<PublicLoad, "ok"> | "missingId";
  l: LibraryStrings;
  /** The page title, kept as the h1 so every state names the page. */
  heading: string;
}) {
  const problems = {
    missingId: l.missingId,
    notFound: l.notFound,
    throttled: l.throttled,
    error: l.genericError,
  };
  return (
    <main lang={l.lang} className="mx-auto max-w-3xl space-y-4 p-4 pb-20 sm:p-8">
      <h1 className="text-2xl font-bold">{heading}</h1>
      {load === "loading" ? <p role="status">{l.loading}</p> : <p role="alert">{problems[load]}</p>}
      <p>
        <Link href="/library" className="inline-flex min-h-11 items-center underline">
          {l.backToLibrary}
        </Link>
      </p>
    </main>
  );
}

/** Level in words and in a style of its own, so research never reads like medical. */
export function LevelLabel({ level, l }: { level: Level; l: LibraryStrings }) {
  if (level === "research") {
    return (
      <span className="inline-block rounded border-2 border-dashed border-current px-2 font-semibold">
        {l.levelResearch}
      </span>
    );
  }
  if (level === "medical") {
    return <span className="inline-block rounded border border-current px-2">{l.levelMedical}</span>;
  }
  return <span>{l.levelNone}</span>;
}

export function OriginWord({ origin, t }: { origin: Origin; t: ProtocolStrings }) {
  return (
    <span>
      {t.origin} {wordOf(origin, originWords(t), origin)}
    </span>
  );
}

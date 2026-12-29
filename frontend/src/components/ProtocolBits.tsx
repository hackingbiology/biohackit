// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Fetched } from "@/lib/protocols";
import type { ProtocolStrings } from "@/lib/i18n";

export type Load = "loading" | "ok" | "notFound" | "signIn" | "refused" | "error";

export interface Loaded<T> {
  load: Load;
  data: T | null;
  detail: string;
}

function loadOf<T>(res: Fetched<T>): Load {
  if (res.data) return "ok";
  if (res.status === 404) return "notFound";
  if (res.status === 401 || res.status === 403) return "signIn";
  if (res.status === 400) return "refused";
  return "error";
}

/** Runs the read once per `key`; `key` null waits (the id is read after hydration). */
export function useLoaded<T>(
  key: string | null,
  read: () => Promise<Fetched<T>>,
): Loaded<T> {
  const [state, setState] = useState<Loaded<T>>({ load: "loading", data: null, detail: "" });
  useEffect(() => {
    if (key === null) return;
    let live = true;
    read()
      .then((res) => {
        if (live) setState({ load: loadOf(res), data: res.data, detail: res.detail });
      })
      .catch(() => {
        if (live) setState({ load: "error", data: null, detail: "" });
      });
    return () => {
      live = false;
    };
    // `read` closes over `key`; re-reading on its identity would loop.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return state;
}

/** The ids of a protocol URL: /protocols/{id}[/diff]. */
export function protocolIdFromPath(pathname: string): string {
  const parts = pathname.split("/").filter(Boolean);
  const at = parts.indexOf("protocols");
  return at >= 0 ? (parts[at + 1] ?? "") : "";
}

/** The page state that is not the data: loading, or a plain-language problem. */
export function ProblemView({
  load,
  detail,
  t,
  back,
  notFoundText,
}: {
  load: Exclude<Load, "ok">;
  detail: string;
  t: ProtocolStrings;
  back: { href: string; label: string };
  /** Replaces the protocol-not-found message where a 404 can mean something else. */
  notFoundText?: string;
}) {
  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-4 p-4 sm:p-8">
      {load === "loading" ? (
        <p>{t.loading}</p>
      ) : (
        <div role="alert" aria-live="assertive" className="space-y-2">
          {load === "notFound" && <h1 className="text-2xl font-bold">{notFoundText ?? t.notFound}</h1>}
          {load === "signIn" && (
            <p>
              {t.signIn}{" "}
              <Link href="/sign-in" className="underline">
                {t.signInLink}
              </Link>
            </p>
          )}
          {load === "refused" && (
            <p>
              {t.refused} {detail}
            </p>
          )}
          {load === "error" && <p>{t.genericError}</p>}
        </div>
      )}
      <p>
        <Link href={back.href} className="underline">
          {back.label}
        </Link>
      </p>
    </main>
  );
}

/** Origin, level and state as the API gave them, in words; an unknown value is shown as received. */
export function wordOf(value: string, words: Record<string, string>, fallback: string): string {
  if (value === "") return fallback;
  return words[value] ?? value;
}

export function originWords(t: ProtocolStrings): Record<string, string> {
  return { curated: t.originCurated, community: t.originCommunity };
}

export function levelWords(t: ProtocolStrings): Record<string, string> {
  return { medical: t.levelMedical, research: t.levelResearch };
}

export function stateWords(t: ProtocolStrings): Record<string, string> {
  return {
    draft: t.stateDraft,
    active: t.stateActive,
    paused: t.statePaused,
    completed: t.stateCompleted,
  };
}

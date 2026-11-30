// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { todayStrings, pickLocale, type TodayStrings } from "@/lib/i18n";
import {
  fetchToday,
  localDate,
  markDone,
  type ItemKind,
  type TodayItem,
} from "@/lib/today";

const KINDS: ItemKind[] = ["intake", "therapy_session", "exercise_session"];

type Load = "loading" | "signedOut" | "error" | "ready";

function TodayRow({
  item,
  t,
  failed,
  onDone,
}: {
  item: TodayItem;
  t: TodayStrings;
  failed: boolean;
  onDone: () => void;
}) {
  const state = item.state ? (t.states[item.state] ?? item.state) : t.notMarked;
  const isDone = item.state === "done";
  return (
    <li className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <p className="font-semibold">{item.name}</p>
      <p className="text-sm">{item.time ?? t.noSetTime}</p>
      <p role="status" className="text-sm">
        {state}
      </p>
      <Button
        variant="secondary"
        className="mt-2 min-h-11"
        aria-label={`${t.markDone}: ${item.name}`}
        aria-disabled={isDone}
        onClick={isDone ? undefined : onDone}
      >
        {t.done}
      </Button>
      {failed && (
        <p role="alert" className="mt-2 text-sm">
          {t.markError}
        </p>
      )}
    </li>
  );
}

export default function TodayPage() {
  const t = todayStrings[pickLocale("en")];
  const [load, setLoad] = useState<Load>("loading");
  const [items, setItems] = useState<TodayItem[]>([]);
  const [failedUrl, setFailedUrl] = useState("");

  useEffect(() => {
    let live = true;
    fetchToday(localDate())
      .then((result) => {
        if (!live) return;
        if (result.status === 401 || result.status === 403) setLoad("signedOut");
        else if (result.status !== 200) setLoad("error");
        else {
          setItems(result.items);
          setLoad("ready");
        }
      })
      .catch(() => live && setLoad("error"));
    return () => {
      live = false;
    };
  }, []);

  async function done(item: TodayItem) {
    setFailedUrl("");
    const ok = await markDone(item).catch(() => false);
    if (!ok) {
      setFailedUrl(item.mark_url);
      return;
    }
    setItems((all) =>
      all.map((i) => (i.mark_url === item.mark_url ? { ...i, state: "done" } : i)),
    );
  }

  return (
    <main className="mx-auto max-w-xl px-4 py-6">
      <h1 className="mb-4 text-2xl font-bold">{t.title}</h1>
      {load === "loading" && <p>{t.loading}</p>}
      {load === "error" && <p role="alert">{t.loadError}</p>}
      {load === "signedOut" && (
        <p>
          {t.signedOut}{" "}
          <Link href="/sign-in" className="underline">
            {t.signIn}
          </Link>
        </p>
      )}
      {load === "ready" && items.length === 0 && <p>{t.empty}</p>}
      {load === "ready" &&
        KINDS.map((kind) => {
          const group = items.filter((i) => i.kind === kind);
          if (group.length === 0) return null;
          return (
            <section key={kind} className="mb-6">
              <h2 className="mb-2 text-lg font-semibold">{t.groups[kind]}</h2>
              <ul className="space-y-2">
                {group.map((item) => (
                  <TodayRow
                    key={item.mark_url}
                    item={item}
                    t={t}
                    failed={failedUrl === item.mark_url}
                    onDone={() => done(item)}
                  />
                ))}
              </ul>
            </section>
          );
        })}
    </main>
  );
}

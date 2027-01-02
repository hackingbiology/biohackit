// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { useBrowserLocale } from "@/lib/browser-locale";
import { intakesStrings, todayStrings, type TodayStrings } from "@/lib/i18n";
import { intakeNames, type NoSchedule } from "@/lib/intakes";
import { takingStrings } from "@/lib/taking-strings";
import {
  canJoinGroup,
  fetchToday,
  groupUrls,
  localDate,
  markDone,
  markGroup,
  undoGroup,
  type GroupFailure,
  type ItemKind,
  type MarkedGroup,
  type TodayItem,
} from "@/lib/today";
import { TimeGroup, type Notice } from "./TimeGroup";

const KINDS: ItemKind[] = ["intake", "therapy_session", "exercise_session"];

type Load = "loading" | "signedOut" | "error" | "ready";
type Message = "alreadyMarked" | "listChanged" | "loadError";

function TodayRow({
  item,
  name,
  t,
  failed,
  pending,
  onDone,
}: {
  item: TodayItem;
  name: string;
  t: TodayStrings;
  failed: boolean;
  pending: boolean;
  onDone: () => Promise<boolean>;
}) {
  const statusRef = useRef<HTMLParagraphElement>(null);
  const state = item.state ? (t.states[item.state] ?? item.state) : t.notMarked;
  return (
    <li className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <p className="font-semibold">{name}</p>
      {/* The time of an intake is the heading of its group. */}
      {item.kind !== "intake" && <p className="text-sm">{item.time ?? t.noSetTime}</p>}
      <p ref={statusRef} tabIndex={-1} role="status" className="text-sm">
        {state}
      </p>
      {item.state === null && (
        <Button
          variant="secondary"
          className="mt-2 min-h-11 min-w-11"
          aria-label={`${t.markDone}: ${name}`}
          aria-disabled={pending}
          onClick={
            pending
              ? undefined
              : async () => {
                  // The Done button unmounts on success: keep focus in the row (WCAG 2.4.3).
                  if (await onDone()) statusRef.current?.focus();
                }
          }
        >
          {t.done}
        </Button>
      )}
      {failed && (
        <p role="alert" className="mt-2 text-sm">
          {t.markError}
        </p>
      )}
    </li>
  );
}

/** The intakes by time of day, in the order of the list. */
function byTime(intakes: TodayItem[]): [string | null, TodayItem[]][] {
  const times = new Map<string | null, TodayItem[]>();
  for (const item of intakes) times.set(item.time, [...(times.get(item.time) ?? []), item]);
  return [...times];
}

/** How many interventions have no schedule, with a link and their names for each protocol. */
function NoScheduleNotice({ rows, t }: { rows: NoSchedule[]; t: TodayStrings }) {
  const protocols = [...new Set(rows.map((r) => r.protocol))].map((id) => {
    const own = rows.filter((r) => r.protocol === id);
    return { id, title: own[0].protocol_title, names: own.map((r) => r.intervention).join(", ") };
  });
  const text = rows.length === 1 ? t.noScheduleOne : t.noScheduleMany.replace("{n}", String(rows.length));
  return (
    <div className="mb-6 rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <p>{text}</p>
      <ul>
        {protocols.map(({ id, title, names }) => (
          <li key={id} className="break-words">
            <Link
              href={`/protocols/${id}`}
              className="inline-flex min-h-11 max-w-full items-center underline underline-offset-4"
            >
              <span className="min-w-0 break-words">
                {protocols.length === 1 ? t.addSchedule : `${t.addSchedule}: ${title}`}
              </span>
            </Link>
            <p className="text-sm">{names}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function TodayPage() {
  const locale = useBrowserLocale();
  const t = todayStrings[locale];
  const [load, setLoad] = useState<Load>("loading");
  const [items, setItems] = useState<TodayItem[]>([]);
  const [noSchedule, setNoSchedule] = useState<NoSchedule[]>([]);
  const [failedUrl, setFailedUrl] = useState("");
  const [pending, setPending] = useState<string[]>([]);
  const [message, setMessage] = useState<Message | null>(null);
  // By time of day: what the last group action did, and what its "Undo" sends.
  const [notices, setNotices] = useState<Record<string, Notice | null>>({});
  const [undos, setUndos] = useState<Record<string, MarkedGroup | null>>({});
  const messageRef = useRef<HTMLParagraphElement>(null);
  const signedOutRef = useRef<HTMLParagraphElement>(null);
  // The same as `pending`, but known at once: a second tap comes before the next render.
  const sending = useRef(new Set<string>());

  useEffect(() => {
    let live = true;
    fetchToday(localDate())
      .then((result) => {
        if (!live) return;
        if (result.status === 401 || result.status === 403) setLoad("signedOut");
        else if (result.status !== 200) setLoad("error");
        else {
          setItems(result.items);
          setNoSchedule(result.noSchedule);
          setLoad("ready");
        }
      })
      .catch(() => live && setLoad("error"));
    return () => {
      live = false;
    };
  }, []);

  // The row that had the focus is gone after a reload: the message takes it (WCAG 2.4.3).
  useEffect(() => {
    if (message !== null) messageRef.current?.focus();
  }, [message]);

  // Signed out while the list was shown: the control that had the focus is gone.
  useEffect(() => {
    if (load === "signedOut" && items.length > 0) signedOutRef.current?.focus();
  }, [load, items]);

  async function reload(found: Message) {
    const result = await fetchToday(localDate()).catch(() => null);
    if (result?.status === 200) {
      setItems(result.items);
      setNoSchedule(result.noSchedule);
    }
    setMessage(result?.status === 200 ? found : "loadError");
  }

  /** False when a request about one of these intakes is on its way: nothing is sent twice. */
  function begin(urls: string[]): boolean {
    if (urls.some((u) => sending.current.has(u))) return false;
    urls.forEach((u) => sending.current.add(u));
    setPending([...sending.current]);
    setFailedUrl("");
    setMessage(null);
    return true;
  }

  function end(urls: string[]) {
    urls.forEach((u) => sending.current.delete(u));
    setPending([...sending.current]);
  }

  function setStates(urls: string[], state: string | null) {
    setItems((all) => all.map((i) => (urls.includes(i.mark_url) ? { ...i, state } : i)));
  }

  const setNotice = (time: string, notice: Notice | null) =>
    setNotices((all) => ({ ...all, [time]: notice }));
  const setUndo = (time: string, group: MarkedGroup | null) =>
    setUndos((all) => ({ ...all, [time]: group }));

  async function groupFailed(time: string, failure: GroupFailure) {
    if (failure === "signedOut") setLoad("signedOut");
    else if (failure === "changed") await reload("listChanged");
    else setNotice(time, { kind: failure });
  }

  async function markTime(time: string, chosen: TodayItem[]) {
    const urls = chosen.map((i) => i.mark_url);
    if (!begin(urls)) return;
    setNotice(time, null);
    const result = await markGroup(chosen).catch(() => "failed" as const);
    if (typeof result === "string") await groupFailed(time, result);
    else {
      setStates(groupUrls(result), "done");
      if (result.items.length > 0) {
        setUndo(time, result);
        setNotice(time, { kind: "marked", n: result.items.length });
      }
      // Some were marked elsewhere in the meantime: their states are read, not guessed.
      if (result.items.length < chosen.length) await reload("listChanged");
    }
    end(urls);
  }

  async function undoTime(time: string, group: MarkedGroup) {
    const urls = groupUrls(group);
    if (!begin(urls)) return;
    setNotice(time, null);
    const result = await undoGroup(group).catch(() => "failed" as const);
    if (typeof result === "string") {
      if (result === "changed") setUndo(time, null);
      await groupFailed(time, result);
    } else {
      setStates(groupUrls(result), null);
      setUndo(time, null);
      if (result.items.length > 0) setNotice(time, { kind: "undone", n: result.items.length });
      if (result.items.length < group.items.length) await reload("listChanged");
    }
    end(urls);
  }

  async function done(item: TodayItem): Promise<boolean> {
    if (!begin([item.mark_url])) return false;
    const result = await markDone(item).catch(() => "failed" as const);
    if (result === "alreadyMarked") await reload("alreadyMarked");
    end([item.mark_url]);
    if (result === "alreadyMarked") return false;
    if (result === "failed") {
      setFailedUrl(item.mark_url);
      return false;
    }
    setStates([item.mark_url], "done");
    return true;
  }

  const names = intakeNames(
    items.filter((i) => i.kind === "intake"),
    intakesStrings[locale].occurrence,
  );

  function nameOf(item: TodayItem): string {
    if (item.kind === "exercise_session") return t.exerciseKinds[item.name] ?? item.name;
    return names.get(item.mark_url) ?? item.name;
  }

  const rows = (group: TodayItem[]) =>
    group.map((item) => (
      <TodayRow
        key={item.mark_url}
        item={item}
        name={nameOf(item)}
        t={t}
        failed={failedUrl === item.mark_url}
        pending={pending.includes(item.mark_url)}
        onDone={() => done(item)}
      />
    ));

  function timeGroup([time, group]: [string | null, TodayItem[]]) {
    const slot = time ?? "";
    const open = group.filter(canJoinGroup);
    const undo = undos[slot] ?? null;
    return (
      <TimeGroup
        key={slot}
        time={time}
        unmarked={open.length}
        total={group.length}
        notice={notices[slot] ?? null}
        canUndo={undo !== null}
        markBusy={open.some((i) => pending.includes(i.mark_url))}
        undoBusy={undo !== null && groupUrls(undo).some((u) => pending.includes(u))}
        onMark={() => void markTime(slot, open)}
        onUndo={() => undo !== null && void undoTime(slot, undo)}
        t={t}
        tooMany={intakesStrings[locale].tooMany}
      >
        {rows(group)}
      </TimeGroup>
    );
  }

  return (
    <main className="mx-auto max-w-xl px-4 py-6">
      <h1 className="mb-4 text-2xl font-bold">{t.title}</h1>
      <p className="mb-4">
        <Link href="/intakes" className="inline-flex min-h-11 items-center underline underline-offset-4">
          {intakesStrings[locale].todayLink}
        </Link>
        <br />
        <Link href="/taking" className="inline-flex min-h-11 items-center underline underline-offset-4">
          {takingStrings[locale].title}
        </Link>
      </p>
      {message !== null && (
        <p ref={messageRef} tabIndex={-1} role="alert" className="mb-4">
          {message === "alreadyMarked" ? intakesStrings[locale].alreadyMarked : t[message]}
        </p>
      )}
      {load === "loading" && <p>{t.loading}</p>}
      {load === "error" && <p role="alert">{t.loadError}</p>}
      {load === "signedOut" && (
        <p ref={signedOutRef} tabIndex={-1}>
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
              {kind === "intake" ? (
                byTime(group).map(timeGroup)
              ) : (
                <ul className="space-y-2">{rows(group)}</ul>
              )}
            </section>
          );
        })}
      {load === "ready" && (
        <p className="mb-6">
          <Link href="/planner" className="inline-flex min-h-11 items-center underline underline-offset-4">
            {t.plannerLink}
          </Link>
        </p>
      )}
      {load === "ready" && noSchedule.length > 0 && <NoScheduleNotice rows={noSchedule} t={t} />}
    </main>
  );
}

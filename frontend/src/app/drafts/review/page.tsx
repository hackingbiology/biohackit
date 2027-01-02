// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { DRAFT_BUTTON, DRAFT_LINK, DRAFT_MAIN, DraftOthers, DraftReports, lineName, sameDayTexts } from "@/components/DraftLines";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import {
  confirmLines, correctLine, discardDraft, fetchDraft, undoConfirmation, withMoment,
  type Answers, type Corrected, type Correction, type Draft, type DraftLine, type Outcome,
} from "@/lib/drafts";
import { draftsStrings, type DraftsText } from "@/lib/drafts-strings";

type Done = "saved" | "undone" | "discarded" | "corrected";
/** What the page says: the name of its sentence. `lines`: those with a correction that was not saved. */
type Notice =
  | { kind: Exclude<Outcome["kind"], "ok"> | Done | "noneChosen" | "undoGone" | "loading" }
  | { kind: "unsaved"; lines: number[] };

const NO_ANSWERS: Answers = { blocked: [], duplicates: [], sameDay: [] };

function NoticeBox({ notice, draft, answers, t }: { notice: Notice; draft: Draft | null; answers: Answers; t: DraftsText }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => box.current?.focus(), [notice]);
  const { kind } = notice;
  const unsaved = notice.kind === "unsaved";
  const refused = kind === "blocked" || kind === "duplicates" ? answers[kind].map((row) => row.line) : [];
  const named = notice.kind === "unsaved" ? notice.lines : refused;
  const sameDay = kind === "saved" && draft ? draft.lines.flatMap((l) => sameDayTexts(l, draft, answers, t)) : [];
  const calm = ["saved", "undone", "discarded", "corrected", "loading"].includes(kind);
  return (
    <div ref={box} tabIndex={-1} role={calm ? "status" : "alert"} className="rounded-lg border-2 p-3">
      <p>{t[kind]}</p>
      <ul>
        {draft?.lines.filter((l) => named.includes(l.id)).map((l) => (
          <li key={l.id}><a href={`#${unsaved ? "correct" : "line"}-${l.id}`} className={DRAFT_LINK}>{lineName(l, draft, t)}</a></li>
        ))}
        {sameDay.map((text, i) => <li key={i}>{text}</li>)}
      </ul>
      {sameDay.length > 0 && <Link href="/labs" className={DRAFT_LINK}>{t.allReports}</Link>}
    </div>
  );
}

/** What was already saved from this draft, each time with its undo. */
function Saved({ draft, t, busy, onUndo }: { draft: Draft; t: DraftsText; busy: boolean; onUndo: (id: number) => void }) {
  const groups = new Map<number, NonNullable<DraftLine["confirmation"]>[]>();
  for (const { confirmation: c } of draft.lines) if (c) groups.set(c.id, [...(groups.get(c.id) ?? []), c]);
  if (groups.size === 0) return null;
  return (
    <section aria-labelledby="saved-title" className="space-y-3">
      <h2 id="saved-title" className="text-lg font-semibold">{t.savedTitle}</h2>
      <Link href="/labs" className={DRAFT_LINK}>{t.allReports}</Link>
      {[...groups].map(([id, rows]) => {
        const { confirmed_at, undo_until } = rows[0];
        const open = Date.now() < Date.parse(undo_until);
        return (
          <div key={id} className="space-y-2 rounded-lg border p-3">
            <p>{withMoment(t.savedOn, confirmed_at, t.lang).replace("{n}", String(rows.length))}</p>
            {open && <p>{withMoment(t.undoUntil, undo_until, t.lang)}</p>}
            {open && <button type="button" disabled={busy} onClick={() => onUndo(id)} className={DRAFT_BUTTON}>{t.undo}</button>}
          </div>
        );
      })}
    </section>
  );
}

/** One draft at /drafts/review?id=<id>. Nothing is chosen before the person ticks it. */
export default function DraftReviewPage() {
  const t = draftsStrings[useBrowserLocale()];
  useDocumentTitle(t.reviewTitle);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [notice, setNotice] = useState<Notice | null>({ kind: "loading" });
  const [chosen, setChosen] = useState<number[]>([]);
  const [again, setAgain] = useState<number[]>([]);
  const [answers, setAnswers] = useState(NO_ANSWERS);
  const [busy, setBusy] = useState(false);
  const unsaved = useRef(new Set<number>());
  const onUnsaved = useCallback((line: number, yes: boolean) => void unsaved.current[yes ? "add" : "delete"](line), []);

  /** The draft as it is now, or none: earlier ticks do not hold for it. */
  const show = useCallback((next: Draft | null, say: Notice | null) => {
    setDraft(next);
    setNotice(say);
    setChosen([]);
    setAgain([]);
    setAnswers(NO_ANSWERS);
  }, []);

  const read = useCallback(async (say: Notice | null) => {
    const id = new URLSearchParams(window.location.search).get("id") ?? "";
    if (!/^\d+$/.test(id)) return show(null, { kind: "notFound" });
    const { kind, draft: found } = await fetchDraft(Number(id));
    if (found) show(found, say);
    else if (kind === "notFound") show(null, { kind });
    else show(null, { kind: say ? "uncertain" : kind === "signIn" ? kind : "refused" });
  }, [show]);

  useEffect(() => void read(null), [read]);

  async function act(request: Promise<Outcome>, done: Done) {
    setBusy(true);
    await answer(await request, done);
    setBusy(false);
  }

  /** An `uncertain` request may have worked: the draft is read again before another one. */
  async function answer(out: Outcome, done: Done) {
    if (out.kind === "ok") {
      show(out.draft, { kind: done });
      return setAnswers(out.answers);
    }
    if (out.kind === "changed" || out.kind === "uncertain") return read({ kind: out.kind });
    if (out.kind === "notFound" && done === "undone") return read({ kind: "undoGone" });
    if (out.kind === "notFound") return show(null, { kind: done === "discarded" ? done : "notFound" });
    if (out.kind === "blocked" || out.kind === "duplicates") {
      setAnswers(out.answers);
      setAgain(again.filter((id) => out.answers.duplicates.some((row) => row.line === id)));
    }
    setNotice({ kind: out.kind });
  }

  /** A refusal is said in the form, and the draft stays on the page so that the typed text does too.
   *  After a change elsewhere or a lost answer the draft is read again, because its version may be another one. */
  async function correct(from: Draft, line: DraftLine, change: Correction): Promise<Corrected> {
    setBusy(true);
    const out = await correctLine(from, line.id, change);
    const stored = out.kind === "ok" && out.draft !== null;
    const kind = out.kind === "ok" && !stored ? "uncertain" : out.kind;
    const reread = kind === "changed" || kind === "uncertain";
    const now = reread ? (await fetchDraft(from.id)).draft : out.draft;
    if (now) show(now, stored ? { kind: "corrected" } : null);
    else setNotice(null);
    setBusy(false);
    return { ...out, kind, readAgain: reread && now !== null };
  }

  function save(from: Draft) {
    const lines = from.lines.map((l) => l.id).filter((id) => chosen.includes(id));
    if (lines.length === 0) return setNotice({ kind: "noneChosen" });
    const reports = from.lines.filter((l) => lines.includes(l.id)).map((l) => l.parent);
    const waiting = [...unsaved.current].filter((id) => lines.includes(id) || reports.includes(id));
    if (waiting.length > 0) return setNotice({ kind: "unsaved", lines: waiting });
    void act(confirmLines(from, lines, lines.filter((id) => again.includes(id))), "saved");
  }

  const open = draft?.state === "open";
  return (
    <main lang={t.lang} className={DRAFT_MAIN}>
      <h1 className="text-2xl font-bold">{t.reviewTitle}</h1>
      {notice && <NoticeBox {...{ notice, draft, answers, t }} />}
      {draft && (
        <>
          <p>{t.reviewIntro}</p>
          <p>{withMoment(open ? t.openUntil : t.expiredOn, draft.expires_at, t.lang)} {open ? t.correct : t.expired}</p>
          <Saved {...{ draft, t, busy }} onUndo={(id) => void act(undoConfirmation(id), "undone")} />
          <DraftReports
            {...{ draft, answers, chosen, again, busy, onUnsaved, t }}
            onChosen={setChosen}
            onAgain={setAgain}
            onCorrect={(line, change) => correct(draft, line, change)}
          />
          {open && draft.lines.some((l) => l.kind === "lab_result" && !l.confirmation) && (
            <button type="button" disabled={busy} onClick={() => save(draft)} className={DRAFT_BUTTON}>
              {t.save.replace("{n}", String(chosen.length))}
            </button>
          )}
          <DraftOthers draft={draft} kind="intake" title={t.products} t={t} />
          <DraftOthers draft={draft} kind="profile" title={t.codes.profile} t={t} />
          <button
            type="button"
            disabled={busy}
            onClick={() => window.confirm(t.discardAsk) && void act(discardDraft(draft.id), "discarded")}
            className={DRAFT_BUTTON}
          >
            {t.discard}
          </button>
        </>
      )}
      <p><Link href="/drafts" className={DRAFT_LINK}>{t.pasteTitle}</Link></p>
    </main>
  );
}

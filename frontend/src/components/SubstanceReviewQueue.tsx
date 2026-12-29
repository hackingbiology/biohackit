// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState, type Dispatch, type SetStateAction } from "react";
import { Message, problemText, useMessage } from "@/components/SubstanceReviewBits";
import type { ReviewStrings } from "@/lib/i18n";
import { langAttr } from "@/lib/lang";
import { rejectItem, resolveItem, type ReviewItem, type Substance } from "@/lib/substances";

interface RowProps {
  item: ReviewItem;
  t: ReviewStrings;
  catalog: Substance[];
  nameOf: (id: number) => string;
  /** Receives the item as the API answered, so the row shows what the server holds. */
  onChanged: (item: ReviewItem) => void;
}

function QueueRow({ item, t, catalog, nameOf, onChanged }: RowProps) {
  const [choice, setChoice] = useState("");
  const [invalid, setInvalid] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const message = useMessage(`queue-message-${item.id}`);
  const confirmButton = useRef<HTMLButtonElement | null>(null);
  const rejectButton = useRef<HTMLButtonElement | null>(null);
  const [restoreFocus, setRestoreFocus] = useState(false);
  const selectId = `choose-${item.id}`;
  const suggested = item.candidate_substance_ids;
  const others = catalog.filter((s) => !suggested.includes(s.id));

  useEffect(() => {
    if (confirming) confirmButton.current?.focus();
  }, [confirming]);

  useEffect(() => {
    if (restoreFocus && !confirming) {
      rejectButton.current?.focus();
      setRestoreFocus(false);
    }
  }, [restoreFocus, confirming]);

  function cancelReject() {
    setConfirming(false);
    setRestoreFocus(true);
  }

  async function send(call: () => ReturnType<typeof rejectItem>, done: (saved: ReviewItem) => string) {
    setBusy(true);
    setConfirming(false);
    try {
      const res = await call();
      if (res.data) {
        onChanged(res.data);
        message.say(done(res.data));
      } else {
        message.say(problemText(res, t));
      }
    } catch {
      message.say(t.failed);
    } finally {
      setBusy(false);
    }
  }

  function resolve() {
    if (choice === "") {
      setInvalid(true);
      message.say(t.needChoice);
      return;
    }
    setInvalid(false);
    void send(
      () => resolveItem(item.id, Number(choice)),
      (saved) => `${t.resolvedTo} ${saved.resolved_substance === null ? "" : nameOf(saved.resolved_substance)}`,
    );
  }

  const open = item.status === "open";
  return (
    <li className="space-y-2 rounded border border-slate-700 p-3 break-words">
      <p>
        <span className="font-medium">{t.submittedName}</span> <span lang={langAttr(item.language)}>{item.submitted_name}</span>
      </p>
      <p>
        {t.language} {item.language === "" ? t.languageNone : item.language}
      </p>
      <p>
        {t.reason} {t.reasonNames[item.reason] ?? t.reasonUnknown}
      </p>
      <p>
        {t.candidates}{" "}
        {suggested.length === 0 ? t.candidatesNone : suggested.map((id) => nameOf(id)).join(", ")}
      </p>
      {open && (
        <div className="space-y-3">
          <div className="space-y-1">
            <label htmlFor={selectId} className="block font-medium">
              {t.chooseLabel}
            </label>
            <select
              id={selectId}
              value={choice}
              onChange={(e) => setChoice(e.target.value)}
              aria-invalid={invalid}
              aria-describedby={invalid ? message.id : undefined}
              className="w-full min-h-11 rounded border p-2"
            >
              <option value="">{t.choosePrompt}</option>
              {suggested.length > 0 && (
                <optgroup label={t.chooseCandidates}>
                  {suggested.map((id) => (
                    <option key={id} value={id}>
                      {nameOf(id)}
                    </option>
                  ))}
                </optgroup>
              )}
              <optgroup label={t.chooseOthers}>
                {others.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </optgroup>
            </select>
          </div>
          {!confirming && (
            <div className="flex flex-wrap gap-2">
              <button type="button" disabled={busy} onClick={resolve} className="min-h-11 rounded border px-4 py-2 font-medium">
                {busy ? t.working : t.resolveButton}
              </button>
              <button
                type="button"
                ref={rejectButton}
                disabled={busy}
                onClick={() => setConfirming(true)}
                className="min-h-11 rounded border px-4 py-2 font-medium"
              >
                {t.rejectButton}
              </button>
            </div>
          )}
          {confirming && (
            <div className="space-y-2">
              <p>{t.rejectAsk}</p>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  ref={confirmButton}
                  onClick={() => void send(() => rejectItem(item.id), () => t.rejected)}
                  className="min-h-11 rounded border px-4 py-2 font-medium"
                >
                  {t.rejectConfirm}
                </button>
                <button type="button" onClick={cancelReject} className="min-h-11 rounded border px-4 py-2 font-medium">
                  {t.rejectCancel}
                </button>
              </div>
            </div>
          )}
        </div>
      )}
      <Message state={message} t={t} />
    </li>
  );
}

interface Props {
  rows: ReviewItem[];
  setRows: Dispatch<SetStateAction<ReviewItem[]>>;
  t: ReviewStrings;
  catalog: Substance[];
}

/** The open review queue: each name is resolved to a substance the reviewer chose, or rejected after a confirm step. */
export function SubstanceReviewQueue({ rows, setRows, t, catalog }: Props) {
  const nameOf = (id: number) => catalog.find((s) => s.id === id)?.name ?? `${t.substanceNumber} ${id}`;
  return (
    <section aria-labelledby="queue-heading" className="space-y-3">
      <h2 id="queue-heading" className="text-xl font-semibold">
        {t.queueHeading}
      </h2>
      {rows.length === 0 && <p>{t.queueEmpty}</p>}
      {rows.length > 0 && (
        <ul className="space-y-3">
          {rows.map((item) => (
            <QueueRow
              key={item.id}
              item={item}
              t={t}
              catalog={catalog}
              nameOf={nameOf}
              onChanged={(saved) => setRows((now) => now.map((r) => (r.id === saved.id ? saved : r)))}
            />
          ))}
        </ul>
      )}
    </section>
  );
}

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState, type Dispatch, type SetStateAction } from "react";
import { Message, problemText, useMessage } from "@/components/SubstanceReviewBits";
import type { ReviewStrings } from "@/lib/i18n";
import { langAttr } from "@/lib/lang";
import { approveSynonym, type Synonym } from "@/lib/substances";

interface RowProps {
  synonym: Synonym;
  t: ReviewStrings;
  nameOf: (id: number) => string;
  onChanged: (synonym: Synonym) => void;
}

function SynonymRow({ synonym, t, nameOf, onChanged }: RowProps) {
  const [busy, setBusy] = useState(false);
  const message = useMessage(`synonym-message-${synonym.id}`);

  async function approve() {
    setBusy(true);
    try {
      const res = await approveSynonym(synonym.id);
      if (res.data) {
        onChanged(res.data);
        message.say(t.approved);
      } else {
        message.say(problemText(res, t));
      }
    } catch {
      message.say(t.failed);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="space-y-2 rounded border border-slate-700 p-3 break-words">
      <p className="font-medium">
        <span lang={langAttr(synonym.language)}>{synonym.name}</span>
      </p>
      <p>
        {t.language} {synonym.language === "" ? t.languageNone : synonym.language}
      </p>
      <p>
        {t.synonymSource} {synonym.source === "" ? t.sourceNone : synonym.source}
      </p>
      <p>
        {t.synonymFor} {nameOf(synonym.substance)}
      </p>
      {synonym.reviewer === null && (
        <button type="button" disabled={busy} onClick={() => void approve()} className="min-h-11 rounded border px-4 py-2 font-medium">
          {busy ? t.working : t.approveButton}
        </button>
      )}
      <Message state={message} t={t} />
    </li>
  );
}

interface Props {
  rows: Synonym[];
  setRows: Dispatch<SetStateAction<Synonym[]>>;
  t: ReviewStrings;
  nameOf: (id: number) => string;
  /** Rows approved on this page stay in view, so the answer stays readable. */
  keep: ReadonlySet<number>;
  onKeep: (id: number) => void;
}

/** Synonyms without a reviewer, each approvable on `POST /api/substances/synonyms/<id>/approve/`. */
export function SynonymApproval({ rows, setRows, t, nameOf, keep, onKeep }: Props) {
  const shown = rows.filter((s) => s.reviewer === null || keep.has(s.id));
  return (
    <section aria-labelledby="synonym-heading" className="space-y-3">
      <h2 id="synonym-heading" className="text-xl font-semibold">
        {t.synonymHeading}
      </h2>
      <p>{t.synonymIntro}</p>
      {shown.length === 0 && <p>{t.synonymEmpty}</p>}
      {shown.length > 0 && (
        <ul className="space-y-3">
          {shown.map((s) => (
            <SynonymRow
              key={s.id}
              synonym={s}
              t={t}
              nameOf={nameOf}
              onChanged={(saved) => {
                onKeep(saved.id);
                setRows((now) => now.map((r) => (r.id === saved.id ? saved : r)));
              }}
            />
          ))}
        </ul>
      )}
    </section>
  );
}

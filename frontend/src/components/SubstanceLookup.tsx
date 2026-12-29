// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import { SubstanceCard } from "@/components/SubstanceCard";
import type { SubstanceStrings } from "@/lib/i18n";
import { resolveName, type Resolution } from "@/lib/substances";

const MESSAGE = "lookup-message";
const FIELD = "lookup-name";

/** What the page says about an answer that is not a resolution. */
function problemText(status: number, detail: string, t: SubstanceStrings): string {
  if (status === 400) return detail || t.failed;
  if (status === 429) return t.tooMany;
  if (status === 401 || status === 403) return t.signedOut;
  return t.failed;
}

/** Name lookup on `POST /api/substances/resolve/`: the answer is shown as the API gave it. */
export function SubstanceLookup({ t }: { t: SubstanceStrings }) {
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [invalid, setInvalid] = useState(false);
  const [signedOut, setSignedOut] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Resolution | null>(null);
  const live = useRef<HTMLParagraphElement | null>(null);

  function refuse(text: string, toField: boolean) {
    setResult(null);
    setSignedOut(text === t.signedOut);
    setMessage(text);
    setInvalid(toField);
    if (toField) document.getElementById(FIELD)?.focus();
    else queueMicrotask(() => live.current?.focus());
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (name.trim() === "") {
      refuse(t.needName, true);
      return;
    }
    setBusy(true);
    setInvalid(false);
    setSignedOut(false);
    setMessage("");
    try {
      const res = await resolveName(name.trim());
      if (!res.data) {
        refuse(problemText(res.status, res.detail, t), false);
      } else {
        // Near matches, if the API lists any, are never shown as resolved (Q1996).
        setResult(res.data);
        setMessage(res.data.status === "resolved" && res.data.substance ? t.resolvedLine : t.notUnderstood);
      }
    } catch {
      refuse(t.failed, false);
    } finally {
      setBusy(false);
    }
  }

  const found = result?.status === "resolved" ? result.substance : null;
  return (
    <section aria-labelledby="lookup-heading" className="space-y-3">
      <h2 id="lookup-heading" className="text-xl font-semibold">
        {t.lookupHeading}
      </h2>
      <p>{t.lookupIntro}</p>
      <form onSubmit={submit} noValidate className="space-y-3">
        <div className="space-y-1">
          <label htmlFor={FIELD} className="block font-medium">
            {t.lookupLabel}
          </label>
          <input
            id={FIELD}
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-invalid={invalid}
            aria-describedby={invalid ? MESSAGE : undefined}
            className="w-full min-h-11 rounded border p-2"
          />
        </div>
        <button type="submit" disabled={busy} className="min-h-11 rounded border px-4 py-2 font-medium">
          {busy ? t.working : t.lookupButton}
        </button>
      </form>
      <p id={MESSAGE} ref={live} tabIndex={-1} role="status" aria-live="polite" className="font-semibold">
        {message}
      </p>
      {signedOut && (
        <p>
          <Link href="/sign-in" className="underline">
            {t.signInLink}
          </Link>
        </p>
      )}
      {found && (
        <div className="rounded border border-slate-700 p-3">
          <SubstanceCard substance={found} t={t} />
        </div>
      )}
      {result && !found && result.review_item_id !== null && (
        <p className="text-sm">
          {t.reviewItem} {result.review_item_id}
        </p>
      )}
    </section>
  );
}

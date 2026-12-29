// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// One stored result shown in another UCUM unit (GET /api/labs/results/<id>/convert/).
// The unit is typed by the user; every number shown is a string from the API and the
// reported value and unit stay on screen. No factor or unit list lives in the client.

import { useId, useRef, useState } from "react";
import { fetchResultConversion, type ConversionOutcome, type ResultConversion } from "@/lib/labs";
import type { LabStrings } from "@/lib/i18n";

interface Props {
  resultId: number;
  /** Position and LOINC code, used to name the controls. */
  n: number;
  loinc: string;
  value: string;
  unit: string;
  t: LabStrings;
}

type Shown =
  | { kind: "none" }
  | { kind: "ok"; conversion: ResultConversion }
  | { kind: "problem"; text: string };

function problemOf(out: Exclude<ConversionOutcome, { kind: "ok" }>, t: LabStrings): string {
  switch (out.kind) {
    case "invalid":
      return out.detail || t.convInvalid;
    case "not_found":
      return t.convNotFound;
    case "unauthorised":
      return t.convSignIn;
    case "too_many":
      return t.convTooMany;
    default:
      return t.convError;
  }
}

function Answer({ c, t }: { c: ResultConversion; t: LabStrings }) {
  if (c.converted) {
    const source = c.conversion_source;
    const name = source ? (source.version ? `${source.name} ${source.version}` : source.name) : "";
    return (
      <>
        <p>
          {t.convConvertedLine.replace("{unit}", c.unit).replace("{value}", c.value)}
        </p>
        {name !== "" && (
          <p>
            {t.convSourceLine} {name}
          </p>
        )}
      </>
    );
  }
  return <p>{c.reason === "same_unit" ? t.convSame : t.convNone}</p>;
}

export function ResultConversionControl({ resultId, n, loinc, value, unit, t }: Props) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [shown, setShown] = useState<Shown>({ kind: "none" });
  const [empty, setEmpty] = useState(false);
  const latest = useRef(0);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    const code = typed.trim();
    if (code === "") {
      setEmpty(true);
      input.current?.focus();
      return;
    }
    setEmpty(false);
    setBusy(true);
    const mine = ++latest.current;
    try {
      const out = await fetchResultConversion(resultId, code);
      if (mine !== latest.current) return;
      setShown(
        out.kind === "ok"
          ? { kind: "ok", conversion: out.conversion }
          : { kind: "problem", text: problemOf(out, t) },
      );
    } catch {
      if (mine === latest.current) setShown({ kind: "problem", text: t.convError });
    } finally {
      setBusy(false);
    }
  }

  const label = t.convLabel.replace("{n}", String(n)).replace("{loinc}", loinc);
  const hintId = `${id}-hint`;
  const problemId = `${id}-problem`;
  return (
    <li className="space-y-2 rounded border p-3">
      <p>
        <strong>{t.convReportedLine.replace("{value}", value).replace("{unit}", unit)}</strong>{" "}
        ({loinc})
      </p>
      <form onSubmit={submit} noValidate className="space-y-2">
        <label htmlFor={`${id}-unit`} className="block text-sm font-medium">
          {label}
        </label>
        <p id={hintId} className="text-sm">
          {t.convHint}
        </p>
        <input
          id={`${id}-unit`}
          ref={input}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          value={typed}
          maxLength={64}
          onChange={(e) => setTyped(e.target.value)}
          aria-invalid={empty ? true : undefined}
          aria-describedby={empty ? `${hintId} ${problemId}` : hintId}
          className="block min-h-11 w-full rounded border border-slate-700 bg-transparent px-3 py-2"
        />
        {empty && (
          <p id={problemId} role="alert" className="text-sm text-red-700 dark:text-red-300">
            {t.convNeed}
          </p>
        )}
        <button
          type="submit"
          aria-disabled={busy}
          className="inline-flex min-h-11 items-center rounded border border-slate-700 px-4 py-2 text-sm font-semibold aria-disabled:opacity-50"
        >
          {busy ? t.convWorking : t.convButton}
        </button>
      </form>
      <div role="status" aria-live="polite">
        {shown.kind === "ok" && <Answer c={shown.conversion} t={t} />}
        {shown.kind === "problem" && (
          <p className="rounded border border-red-700 p-2">{shown.text}</p>
        )}
      </div>
    </li>
  );
}

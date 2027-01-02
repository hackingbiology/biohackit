// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// The person corrects a lab result or its report. Values are sent as typed, and no marker is suggested.

import { useEffect, useRef, useState } from "react";
import { fetchMarkers, type Corrected, type Correction, type DraftLine, type Marker } from "@/lib/drafts";
import { placeInWords, wordOf, type DraftsText } from "@/lib/drafts-strings";

export const DRAFT_BUTTON =
  "inline-flex min-h-11 items-center rounded-lg border border-slate-700 px-4 py-2 text-left font-semibold disabled:opacity-60 dark:border-slate-300";
const CONTROL = "block min-h-11 w-full rounded-lg border border-slate-500 bg-white p-2 text-base text-slate-900 dark:bg-slate-900 dark:text-slate-100";
const MARKER = "loinc_code";

export interface CorrectionProps {
  /** False for a line in the record or an expired draft: a form that is already open keeps its text. */
  allowed: boolean;
  busy: boolean;
  onCorrect: (line: DraftLine, change: Correction) => Promise<Corrected>;
  /** Says if the form of a line holds a change that was not stored. */
  onUnsaved: (line: number, unsaved: boolean) => void;
  t: DraftsText;
}

/** Why the correction was not stored. */
function problemText({ kind, code, path, readAgain }: Corrected, t: DraftsText): string {
  if (kind === "invalid") {
    const reason = wordOf(t.codes, code.startsWith("too_") ? "too_long" : code, t.codes.other);
    return `${t.invalid} ${reason} ${t.where.replace("{place}", () => placeInWords(path.replace(/^values\./, ""), t))}`;
  }
  if (kind === "uncertain") return readAgain ? t.lineUncertain : t.uncertain;
  if (kind === "changed" && !readAgain) return t.refused;
  if (kind === "changed") return code === "expired" ? t.lineExpired : code === "already_confirmed" ? t.lineSaved : t.lineChanged;
  return t[kind === "ok" ? "uncertain" : kind];
}

/** Only what differs from the stored line. */
function changeOf(line: DraftLine, typed: Record<string, string>, chosen: string): Correction {
  const values = Object.fromEntries(Object.entries(typed).filter(([field, text]) => text !== line.values[field]));
  return { ...(Object.keys(values).length > 0 ? { values } : {}), ...(chosen ? { loinc_code: chosen } : {}) };
}

/** The list of markers. It starts at "not chosen", also when the line has a marker. */
function MarkerChoice({ line, chosen, onChoose, problem, t }: {
  line: DraftLine;
  chosen: string;
  onChoose: (code: string) => void;
  /** Id of the message about this field, if there is one. */
  problem?: string;
  t: DraftsText;
}) {
  const [markers, setMarkers] = useState<Marker[] | "loading" | null>("loading");
  const id = `correct-${MARKER}-${line.id}`;
  const box = useRef<HTMLDivElement>(null);
  const byHand = useRef(false);
  const load = () => void fetchMarkers().then(setMarkers);
  useEffect(load, []);
  // The button of the retry goes away with the focus: what takes its place gets it, unless the person moved on.
  useEffect(() => {
    const lost = document.activeElement === document.body;
    if (byHand.current && lost) box.current?.querySelector<HTMLElement>("select, [tabindex]")?.focus();
    if (markers !== "loading") byHand.current = false;
  }, [markers]);

  function loadAgain() {
    byHand.current = true;
    setMarkers("loading");
    load();
  }

  return (
    <div ref={box} className="space-y-2">
      {markers === "loading" && <p role="status" tabIndex={-1}>{t.markersLoading}</p>}
      {markers === null && (
        <>
          <p role="alert" tabIndex={-1}>{t.markersFailed}</p>
          <button type="button" onClick={loadAgain} className={DRAFT_BUTTON}>{t.markersAgain}</button>
        </>
      )}
      {Array.isArray(markers) && markers.length === 0 && <p tabIndex={-1}>{t.markersEmpty}</p>}
      {Array.isArray(markers) && markers.length > 0 && (
        <div>
          <label htmlFor={id} className="block font-medium">{t.codes.loinc_code}</label>
          <select
            id={id}
            value={chosen}
            onChange={(e) => onChoose(e.target.value)}
            aria-invalid={problem ? true : undefined}
            aria-describedby={[`${id}-hint`, problem].filter(Boolean).join(" ")}
            className={CONTROL}
          >
            <option value="">{t.notChosen}</option>
            {markers.map((m) => <option key={m.loinc_code} value={m.loinc_code}>{`${m.name} (${m.loinc_code})`}</option>)}
          </select>
          <p id={`${id}-hint`}>{line.biomarker ? t.markerNow.replace("{name}", () => line.biomarker?.name ?? "") : t.markerHint}</p>
        </div>
      )}
    </div>
  );
}

/** The button "Correct …" of one line, or its form. `?correct=<line id>` in the address opens the form. */
export function DraftCorrection({ line, name, allowed, busy, onCorrect, onUnsaved, t }: CorrectionProps & { line: DraftLine; name: string }) {
  const [open, setOpen] = useState(() => allowed && new URLSearchParams(window.location.search).get("correct") === String(line.id));
  // Only what the person typed, so that a field left alone never undoes a change made elsewhere.
  const [typed, setTyped] = useState<Record<string, string>>({});
  const [chosen, setChosen] = useState("");
  const [problem, setProblem] = useState<{ text: string; field: string } | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const message = useRef<HTMLParagraphElement>(null);
  const byHand = useRef(false);
  const unsaved = open && Object.keys(changeOf(line, typed, chosen)).length > 0;

  useEffect(() => {
    onUnsaved(line.id, unsaved);
    return () => onUnsaved(line.id, false);
  }, [onUnsaved, line.id, unsaved]);
  useEffect(() => {
    if (byHand.current) box.current?.querySelector<HTMLElement>("input, button")?.focus();
    byHand.current = false;
  }, [open]);
  useEffect(() => message.current?.focus(), [problem]);

  function turn(next: boolean) {
    byHand.current = true;
    setOpen(next);
    setTyped({});
    setChosen("");
    setProblem(null);
  }

  async function send(event: React.FormEvent) {
    event.preventDefault();
    if (!unsaved) return setProblem({ text: t.nothingChanged, field: "" });
    const out = await onCorrect(line, changeOf(line, typed, chosen));
    if (out.draft) {
      turn(false);
      byHand.current = false; // the message of the page takes the focus
      return;
    }
    const field = out.kind === "invalid" ? out.path.replace(/^values\./, "") : "";
    setProblem({ text: `${problemText(out, t)} ${t.stillThere}`, field });
  }

  if (!open && !allowed) return null;
  const title = t.correctLine.replace("{name}", () => name);
  const messageId = `correct-problem-${line.id}`;
  const about = (field: string) => (problem?.field === field ? messageId : undefined);
  const fields = line.kind === "lab_report" ? ["sample_date", "laboratory"] : ["name", "value", "unit"];
  return (
    <div ref={box} id={`correct-${line.id}`}>
      {!open && <button type="button" onClick={() => turn(true)} className={DRAFT_BUTTON}>{title}</button>}
      {open && (
        <form onSubmit={send} aria-label={title} className="space-y-3 border-t pt-3">
          {fields.map((field) => {
            const id = `correct-${field}-${line.id}`;
            const hint = field === "sample_date" ? `${id}-hint` : undefined;
            return (
              <div key={field}>
                <label htmlFor={id} className="block font-medium">{wordOf(t.codes, field)}</label>
                <input
                  id={id}
                  type="text"
                  value={typed[field] ?? String(line.values[field] ?? "")}
                  onChange={(e) => setTyped({ ...typed, [field]: e.target.value })}
                  spellCheck={false}
                  autoComplete="off"
                  aria-invalid={about(field) ? true : undefined}
                  aria-describedby={[hint, about(field)].filter(Boolean).join(" ") || undefined}
                  className={CONTROL}
                />
                {hint && <p id={hint}>{t.dateHint}</p>}
              </div>
            );
          })}
          {line.kind === "lab_result" && <MarkerChoice {...{ line, chosen, t }} onChoose={setChosen} problem={about(MARKER)} />}
          {problem && <p id={messageId} ref={message} role="alert" tabIndex={-1} className="rounded-lg border-2 p-3">{problem.text}</p>}
          <div className="flex flex-wrap gap-3">
            {allowed && <button type="submit" disabled={busy} className={DRAFT_BUTTON}>{t.saveCorrection}</button>}
            <button type="button" disabled={busy} onClick={() => turn(false)} className={DRAFT_BUTTON}>{t.cancel}</button>
          </div>
        </form>
      )}
    </div>
  );
}

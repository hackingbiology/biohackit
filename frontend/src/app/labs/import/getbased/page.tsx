// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  confirmGetbased,
  previewGetbased,
  rollbackReport,
  type GetbasedFlag,
  type GetbasedPreviewOutcome,
  type GetbasedRow,
} from "@/lib/labs";
import { useBrowserLocale } from "@/lib/browser-locale";
import { labGetbasedStrings, type LabGetbasedStrings } from "@/lib/i18n";

const button =
  "inline-flex items-center justify-center rounded-lg bg-slate-900 dark:bg-slate-100 px-5 py-3 text-sm font-semibold text-white dark:text-slate-900 disabled:opacity-50";

type Preview = Extract<GetbasedPreviewOutcome, { kind: "preview" }>;
type Stored = { reportId: number; count: number; deleted: number; calculated: number };

function fill(text: string, values: Record<string, string | number>): string {
  return Object.entries(values).reduce(
    (out, [k, v]) => out.replaceAll(`{${k}}`, String(v)),
    text,
  );
}

function statusText(row: GetbasedRow, t: LabGetbasedStrings): string {
  if (row.status === "matched") {
    return fill(t.matched, { code: row.loinc_code ?? "" });
  }
  return row.reason.charAt(0).toUpperCase() + row.reason.slice(1);
}

function FlagItem({ flag, t }: { flag: GetbasedFlag; t: LabGetbasedStrings }) {
  const known = (v?: string) => (v && v.trim() ? v : "unknown");
  const hasDetail =
    flag.model_id !== undefined || flag.provider !== undefined || flag.qualifier !== undefined;
  return (
    <div>
      {flag.text}
      {hasDetail && (
        <>
          <br />
          {fill(t.aiDetail, {
            model: known(flag.model_id),
            provider: known(flag.provider),
            qualifier: known(flag.qualifier),
          })}
        </>
      )}
    </div>
  );
}

function RowsTable({ rows, t }: { rows: GetbasedRow[]; t: LabGetbasedStrings }) {
  return (
    <div className="overflow-x-auto" role="region" aria-label={t.tableRegion} tabIndex={0}>
      <table className="w-full border-collapse text-left text-sm">
        <caption className="pb-2 text-left font-semibold">{t.tableCaption}</caption>
        <thead>
          <tr>
            <th scope="col">{t.colMarker}</th>
            <th scope="col">{t.colValue}</th>
            <th scope="col">{t.colUnit}</th>
            <th scope="col">{t.colDate}</th>
            <th scope="col">{t.colStatus}</th>
            <th scope="col">{t.colFlags}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={`${r.marker}-${r.date ?? ""}-${i}`} className="border-t align-top">
              <th scope="row">{r.marker}</th>
              <td>{r.value ?? ""}</td>
              <td>{r.unit ?? ""}</td>
              <td>{r.date ?? ""}</td>
              <td>
                {statusText(r, t)}
                {r.status === "matched" && r.mapping_source && (
                  <>
                    <br />
                    {fill(t.mappingSource, { source: r.mapping_source })}
                  </>
                )}
              </td>
              <td>
                {r.flags.length === 0
                  ? t.noFlags
                  : r.flags.map((f) => <FlagItem key={f.code} flag={f} t={t} />)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function LabGetbasedImportPage() {
  const t = labGetbasedStrings[useBrowserLocale()];
  const [file, setFile] = useState<File | null>(null);
  const [profileIds, setProfileIds] = useState<string[] | null>(null);
  const [profileId, setProfileId] = useState("");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [stored, setStored] = useState<Stored | null>(null);
  const [undone, setUndone] = useState(false);
  const [message, setMessage] = useState("");
  const [signIn, setSignIn] = useState(false);
  const [refusedRows, setRefusedRows] = useState<GetbasedRow[]>([]);
  const [busy, setBusy] = useState(false);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const profileRef = useRef<HTMLFieldSetElement>(null);

  useEffect(() => {
    if (preview || stored) headingRef.current?.focus();
  }, [preview, stored, undone]);

  useEffect(() => {
    if (profileIds && !preview) profileRef.current?.focus();
  }, [profileIds, preview]);

  function clearOutcome() {
    setMessage("");
    setSignIn(false);
    setRefusedRows([]);
  }

  function fail(status: number, detail: string) {
    setSignIn(status === 401 || status === 403);
    if (status === 401 || status === 403) setMessage(t.signIn);
    else if (status === 429) setMessage(t.tooMany);
    else setMessage(status === 400 && detail ? detail : t.genericError);
  }

  async function runPreview(chosen?: string) {
    if (!file) {
      setMessage(t.noFile);
      return;
    }
    setBusy(true);
    clearOutcome();
    try {
      const res = await previewGetbased(file, chosen);
      if (res.kind === "choose_profile") {
        setProfileIds(res.profileIds);
        setPreview(null);
      } else if (res.kind === "preview") {
        setPreview(res);
      } else {
        setPreview(null);
        fail(res.status, res.detail);
      }
    } catch {
      setPreview(null);
      setMessage(t.genericError);
    } finally {
      setBusy(false);
    }
  }

  async function onSave() {
    if (!file || !preview?.canConfirm) return;
    setBusy(true);
    clearOutcome();
    try {
      const res = await confirmGetbased(file, profileId || undefined);
      if (res.kind === "stored") {
        setStored({
          reportId: res.reportId,
          count: res.storedCount,
          deleted: res.leftOutDeleted,
          calculated: res.leftOutCalculated,
        });
      } else if (res.kind === "refused") {
        setRefusedRows(res.rows);
        setMessage(`${t.refused} ${t.nothingStored}`);
      } else fail(res.status, res.detail);
    } catch {
      setMessage(t.genericError);
    } finally {
      setBusy(false);
    }
  }

  async function onUndo() {
    if (!stored || !window.confirm(t.undoConfirm)) return;
    setBusy(true);
    clearOutcome();
    try {
      const res = await rollbackReport(stored.reportId);
      if (res.status === 204) setUndone(true);
      else if (res.status === 401 || res.status === 403) fail(res.status, "");
      else setMessage(t.undoFailed);
    } catch {
      setMessage(t.undoFailed);
    } finally {
      setBusy(false);
    }
  }

  const locked = stored !== null && !undone;
  const needsProfile = profileIds !== null && preview === null;

  return (
    <main className="mx-auto max-w-3xl space-y-6 p-4 pb-20 sm:p-8">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.intro}</p>
      <p>
        <Link href="/labs/import" className="underline">
          {t.csvLink}
        </Link>
      </p>

      <div role="alert" aria-live="assertive">
        {message !== "" && (
          <div className="rounded border border-red-700 p-3">
            <p>
              {message}{" "}
              {signIn && (
                <Link href="/sign-in" className="underline">
                  {t.signInLink}
                </Link>
              )}
            </p>
            {refusedRows.length > 0 && (
              <ul className="list-disc pl-5">
                {refusedRows.map((r, i) => (
                  <li key={`${r.marker}-${i}`}>
                    {r.marker}: {r.reason}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      <div className="space-y-2">
        <label htmlFor="getbased-file" className="block font-semibold">
          {t.fileLabel}
        </label>
        <input
          id="getbased-file"
          type="file"
          accept=".json,application/json"
          aria-describedby="getbased-file-help"
          disabled={busy || locked}
          onChange={(e) => {
            setFile(e.target.files?.[0] ?? null);
            setProfileIds(null);
            setProfileId("");
            setPreview(null);
            setStored(null);
            setUndone(false);
            clearOutcome();
          }}
          className="block w-full text-sm"
        />
        <p id="getbased-file-help" className="text-sm">
          {t.fileHelp}
        </p>
        {locked && stored && (
          <p id="saved-lock" className="font-medium">
            {fill(t.savedLock, { id: stored.reportId })}
          </p>
        )}
        <button
          type="button"
          className={button}
          disabled={busy || locked}
          aria-describedby={locked ? "saved-lock" : undefined}
          onClick={() => {
            setProfileIds(null);
            setProfileId("");
            setStored(null);
            setUndone(false);
            runPreview();
          }}
        >
          {busy && !stored ? t.checking : t.check}
        </button>
      </div>

      {needsProfile && profileIds && (
        <fieldset
          ref={profileRef}
          tabIndex={-1}
          className="space-y-2"
          aria-describedby="profile-help"
        >
          <legend className="font-semibold">{t.profileLegend}</legend>
          <p id="profile-help" className="text-sm">
            {t.profileHelp}
          </p>
          {profileIds.map((id) => (
            <div key={id}>
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="profile"
                  value={id}
                  checked={profileId === id}
                  disabled={busy}
                  onChange={() => setProfileId(id)}
                />
                <span>{id}</span>
              </label>
            </div>
          ))}
          {profileId === "" && (
            <p id="profile-none" className="text-sm font-medium">
              {t.profileNone}
            </p>
          )}
          <button
            type="button"
            className={button}
            disabled={busy || profileId === ""}
            aria-describedby={profileId === "" ? "profile-none" : undefined}
            onClick={() => runPreview(profileId)}
          >
            {t.profileChoose}
          </button>
        </fieldset>
      )}

      {preview && !stored && (
        <section aria-labelledby="summary-heading" className="space-y-4">
          <h2
            id="summary-heading"
            tabIndex={-1}
            ref={headingRef}
            className="text-lg font-semibold"
          >
            {fill(t.summary, {
              total: preview.summary.total,
              matched: preview.summary.matched,
              notRecognised: preview.summary.not_recognised,
              leftOut: preview.summary.left_out,
            })}
          </h2>
          <RowsTable rows={preview.rows} t={t} />
          {!preview.canConfirm && (
            <p id="save-blocked" className="font-medium">
              {t.saveBlocked}
            </p>
          )}
          <button
            type="button"
            className={button}
            disabled={!preview.canConfirm || busy}
            aria-describedby={preview.canConfirm ? undefined : "save-blocked"}
            onClick={onSave}
          >
            {busy ? t.saving : t.save}
          </button>
        </section>
      )}

      {stored && (
        <section aria-labelledby="saved-heading" className="space-y-3">
          <h2
            id="saved-heading"
            tabIndex={-1}
            ref={headingRef}
            className="text-lg font-semibold"
          >
            {undone ? t.undone : t.savedTitle}
          </h2>
          {!undone && (
            <>
              <p>{fill(t.savedBody, { count: stored.count, id: stored.reportId })}</p>
              <p>{fill(t.leftOut, { deleted: stored.deleted, calculated: stored.calculated })}</p>
              <p>
                <Link href={`/labs/reports/${stored.reportId}`} className="underline">
                  {t.viewReport}
                </Link>
              </p>
              <p>{t.originalNotKept}</p>
              <button type="button" className={button} disabled={busy} onClick={onUndo}>
                {t.undo}
              </button>
            </>
          )}
        </section>
      )}
    </main>
  );
}

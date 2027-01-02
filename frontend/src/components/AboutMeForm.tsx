// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  ABOUT_FIELDS, changesOf, fetchAbout, saveAbout,
  type About, type AboutField, type Answer, type Problem,
} from "@/lib/about";
import type { AboutText } from "@/lib/about-strings";

const CONTROL = "block min-h-11 w-full rounded-lg border border-slate-500 bg-transparent px-3 py-2 text-base";
const BUTTON = "min-h-11 w-full rounded-lg border border-slate-500 px-4 py-2.5 font-semibold disabled:opacity-60";
const LINK = "inline-flex min-h-11 items-center font-semibold underline underline-offset-4";
const ALERT = "space-y-2 rounded-lg border-2 p-3";

type Refused = Exclude<Answer, { kind: "ok" }>;

/** The message takes the focus at each new problem, so that it is read and found. */
function Alert({ id, problem, children }: { id?: string; problem: Refused; children: React.ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => box.current?.focus(), [problem]);
  return (
    <div id={id} ref={box} role="alert" tabIndex={-1} className={ALERT}>
      {children}
    </div>
  );
}

function ProblemText({ problem, t }: { problem: Problem; t: AboutText }) {
  return (
    <>
      <p>{t[problem]}</p>
      {problem === "signIn" && <Link href="/sign-in?next=/about-me" className={LINK}>{t.signInLink}</Link>}
    </>
  );
}

function Field({ name, label, why, problem, t, children }: {
  name: AboutField;
  label: string;
  why: string;
  problem: Refused | null;
  t: AboutText;
  children: (props: { id: string; name: string; className: string; "aria-describedby": string; "aria-invalid": boolean }) => React.ReactNode;
}) {
  const id = `about-${name}`;
  const refused = problem?.kind === "field" && problem.field === name ? problem : null;
  return (
    <div className="space-y-2">
      <label htmlFor={id} className="block font-semibold">{label}</label>
      <p id={`${id}-why`} className="text-sm">{why}</p>
      {children({
        id,
        name,
        className: CONTROL,
        "aria-describedby": refused ? `${id}-error ${id}-why` : `${id}-why`,
        "aria-invalid": refused !== null,
      })}
      {refused && <Alert id={`${id}-error`} problem={refused}><p>{t.refusals[refused.code]}</p></Alert>}
    </div>
  );
}

/** Date of birth, sex and height: each can stay empty (design-about-me.md section 4). */
export function AboutMeForm({ t }: { t: AboutText }) {
  const [stored, setStored] = useState<About | null>(null);
  const [typed, setTyped] = useState<About | null>(null);
  const [problem, setProblem] = useState<Refused | null>(null);
  const [notice, setNotice] = useState<"saved" | "unchanged" | null>(null);
  const [busy, setBusy] = useState(false);
  // After a lost answer `stored` may be old: the next save sends every field.
  const [unsure, setUnsure] = useState(false);
  const birth = useRef<HTMLInputElement>(null);
  const status = useRef<HTMLParagraphElement>(null);
  const retried = useRef(false);

  // While a save runs the controls are disabled and lose the focus.
  useEffect(() => {
    if (notice) status.current?.focus();
  }, [notice]);

  // "Try again" goes away with its message: the form that replaces it takes the focus.
  useEffect(() => {
    if (!stored || !retried.current) return;
    retried.current = false;
    birth.current?.focus();
  }, [stored]);

  function receive(answer: Answer) {
    if (answer.kind !== "ok") return setProblem(answer);
    setUnsure(false);
    setStored(answer.about);
    setTyped(answer.about);
  }

  useEffect(() => {
    let live = true;
    void fetchAbout().then((answer) => live && receive(answer));
    return () => {
      live = false;
    };
  }, []);

  async function load() {
    retried.current = true;
    setProblem(null);
    receive(await fetchAbout());
  }

  if (!stored || !typed) {
    if (!problem) return <p role="status">{t.loading}</p>;
    return (
      <Alert problem={problem}>
        {problem.kind === "signIn" || problem.kind === "tooFast"
          ? <ProblemText problem={problem.kind} t={t} />
          : <p>{t.loadFailed}</p>}
        <button type="button" onClick={load} className={BUTTON}>{t.retry}</button>
      </Alert>
    );
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!stored || !typed) return;
    setProblem(null);
    setNotice(null);
    // Without this check the empty text that the browser gives for half a date would clear the field.
    if (birth.current?.validity.badInput) {
      return setProblem({ kind: "field", field: "date_of_birth", code: "date_invalid" });
    }
    const changes = changesOf(unsure ? null : stored, typed);
    if (Object.keys(changes).length === 0) return setNotice("unchanged");
    setBusy(true);
    const answer = await saveAbout(changes);
    setBusy(false);
    if (answer.kind === "uncertain") setUnsure(true);
    receive(answer);
    if (answer.kind === "ok") setNotice("saved");
  }

  const edit = (field: AboutField) => (event: { target: { value: string } }) => {
    setNotice(null);
    setTyped({ ...typed, [field]: event.target.value });
  };

  return (
    <form onSubmit={submit} noValidate className="space-y-6">
      {ABOUT_FIELDS.every((field) => stored[field] === "") && <p>{t.nothingGiven}</p>}
      <Field name="date_of_birth" label={t.birth} why={t.birthWhy} problem={problem} t={t}>
        {(props) => (
          <input {...props} ref={birth} type="date" autoComplete="bday" disabled={busy} value={typed.date_of_birth} onChange={edit("date_of_birth")} />
        )}
      </Field>
      <Field name="sex" label={t.sex} why={t.sexWhy} problem={problem} t={t}>
        {(props) => (
          <select {...props} disabled={busy} value={typed.sex} onChange={edit("sex")}>
            {(["", "F", "M", "I", "X", "N"] as const).map((value) => (
              <option key={value} value={value}>{t.sexes[value]}</option>
            ))}
          </select>
        )}
      </Field>
      <Field name="height_cm" label={t.height} why={t.heightWhy} problem={problem} t={t}>
        {(props) => (
          <input {...props} type="text" inputMode="decimal" autoComplete="off" disabled={busy} value={typed.height_cm} onChange={edit("height_cm")} />
        )}
      </Field>
      {problem && problem.kind !== "field" && <Alert problem={problem}><ProblemText problem={problem.kind} t={t} /></Alert>}
      <button type="submit" disabled={busy} className={BUTTON}>{busy ? t.saving : t.save}</button>
      <p ref={status} role="status" tabIndex={-1}>{notice && t[notice]}</p>
    </form>
  );
}

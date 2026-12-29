// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import type { ProtocolStrings } from "@/lib/i18n";
import {
  forkProtocol,
  publishProtocol,
  unpublishProtocol,
  type Acted,
  type Protocol,
} from "@/lib/protocols";

interface Props {
  id: string;
  protocol: Protocol;
  t: ProtocolStrings;
  /** Opens the copy; the page replaces the address, because one shell serves every id. */
  open?: (href: string) => void;
}

interface Notice {
  kind: "done" | "error";
  text: string;
}

const goTo = (href: string): void => window.location.assign(href);

/** The words for a refused or failed call; a 400 is the API's own message. */
function problemOf(res: Acted<unknown>, t: ProtocolStrings): string {
  if (res.status === 400) return res.detail || t.actionRefused;
  if (res.status === 401 || res.status === 403) return t.actionSignIn;
  if (res.status === 404) return t.actionNotFound;
  return t.genericError;
}

function Message({
  id,
  notice,
  innerRef,
}: {
  id: string;
  notice: Notice | null;
  innerRef?: React.RefObject<HTMLParagraphElement | null>;
}) {
  // The live regions stay in the page, so a screen reader announces what is put into them.
  return (
    <>
      <p id={id} ref={innerRef} tabIndex={-1} role="alert" className="font-semibold text-red-800 dark:text-red-300">
        {notice?.kind === "error" ? notice.text : ""}
      </p>
      <p role="status" aria-live="polite">
        {notice?.kind === "done" ? notice.text : ""}
      </p>
    </>
  );
}

function ReasonField({
  name,
  t,
  inputRef,
  invalid,
  errorId,
  hasError,
}: {
  name: string;
  t: ProtocolStrings;
  inputRef: React.RefObject<HTMLTextAreaElement | null>;
  invalid: boolean;
  errorId: string;
  hasError: boolean;
}) {
  const hintId = `${name}-hint`;
  return (
    <div className="space-y-1">
      <label htmlFor={`${name}-reason`} className="block font-medium">
        {t.reasonLabel}
      </label>
      <p id={hintId} className="text-sm">
        {t.reasonHint}
      </p>
      <textarea
        id={`${name}-reason`}
        ref={inputRef}
        rows={3}
        required
        aria-required="true"
        aria-invalid={invalid}
        aria-describedby={hasError ? `${hintId} ${errorId}` : hintId}
        className="w-full rounded border p-2"
      />
    </div>
  );
}

function PublishForm({
  id,
  protocol,
  t,
  onPublished,
}: {
  id: string;
  protocol: Protocol;
  t: ProtocolStrings;
  onPublished: (text: string) => void;
}) {
  const reason = useRef<HTMLTextAreaElement | null>(null);
  const [withheld, setWithheld] = useState<string[]>([]);
  const [change, setChange] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [missing, setMissing] = useState(false);
  const message = useRef<HTMLParagraphElement | null>(null);
  const [busy, setBusy] = useState(false);

  const items = [
    ...protocol.interventions.map((x, i) => ({
      key: `interventions[${i}]`,
      label: t.withholdIntervention.replace("{n}", String(i + 1)).replace("{name}", x.name),
    })),
    ...protocol.measures.map((x, i) => ({
      key: `measures[${i}]`,
      label: t.withholdMeasure.replace("{n}", String(i + 1)).replace("{name}", x.loinc_code),
    })),
  ];
  const toggle = (key: string) =>
    setWithheld((now) => (now.includes(key) ? now.filter((k) => k !== key) : [...now, key]));

  async function submit(event: FormEvent) {
    event.preventDefault();
    const text = reason.current?.value.trim() ?? "";
    if (text === "") {
      setMissing(true);
      setNotice({ kind: "error", text: t.reasonRequired });
      reason.current?.focus();
      return;
    }
    setBusy(true);
    setMissing(false);
    setNotice(null);
    try {
      const res = await publishProtocol(id, text, change ? withheld : null);
      if (res.data) {
        onPublished(t.publishDone);
      } else {
        setNotice({ kind: "error", text: problemOf(res, t) });
        queueMicrotask(() => message.current?.focus());
      }
    } catch {
      setNotice({ kind: "error", text: t.genericError });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-3" aria-labelledby="publish-heading">
      <h3 id="publish-heading" className="text-lg font-semibold">
        {t.publishHeading}
      </h3>
      <p>{t.publishIntro}</p>
      {items.length > 0 && (
        <fieldset className="space-y-2">
          <legend className="font-medium">{t.withholdLegend}</legend>
          <label className="flex items-start gap-2 py-1">
            <input
              type="checkbox"
              checked={change}
              onChange={() => setChange((now) => !now)}
              className="mt-1 h-5 w-5"
            />
            <span>{t.withholdChange}</span>
          </label>
          <p className="text-sm">{t.withholdHint}</p>
          {change && items.map((item) => (
            <label key={item.key} className="flex items-start gap-2 py-1">
              <input
                type="checkbox"
                checked={withheld.includes(item.key)}
                onChange={() => toggle(item.key)}
                className="mt-1 h-5 w-5"
              />
              <span>{item.label}</span>
            </label>
          ))}
        </fieldset>
      )}
      <ReasonField
        name="publish"
        t={t}
        inputRef={reason}
        invalid={missing}
        errorId="publish-error"
        hasError={notice?.kind === "error"}
      />
      <Message id="publish-error" notice={notice} innerRef={message} />
      <button type="submit" disabled={busy} className="min-h-11 rounded border px-4 py-2 font-medium">
        {busy ? t.working : t.publishButton}
      </button>
    </form>
  );
}

function UnpublishForm({
  id,
  t,
  onUnpublished,
}: {
  id: string;
  t: ProtocolStrings;
  onUnpublished: (text: string) => void;
}) {
  const reason = useRef<HTMLTextAreaElement | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [missing, setMissing] = useState(false);
  const message = useRef<HTMLParagraphElement | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const text = reason.current?.value.trim() ?? "";
    if (text === "") {
      setMissing(true);
      setNotice({ kind: "error", text: t.reasonRequired });
      reason.current?.focus();
      return;
    }
    setBusy(true);
    setMissing(false);
    setNotice(null);
    try {
      const res = await unpublishProtocol(id, text);
      if (res.data) {
        onUnpublished(t.unpublishDone);
      } else {
        setNotice({ kind: "error", text: problemOf(res, t) });
        queueMicrotask(() => message.current?.focus());
      }
    } catch {
      setNotice({ kind: "error", text: t.genericError });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-3" aria-labelledby="unpublish-heading">
      <h3 id="unpublish-heading" className="text-lg font-semibold">
        {t.unpublishHeading}
      </h3>
      <p>{t.unpublishIntro}</p>
      <ReasonField
        name="unpublish"
        t={t}
        inputRef={reason}
        invalid={missing}
        errorId="unpublish-error"
        hasError={notice?.kind === "error"}
      />
      <Message id="unpublish-error" notice={notice} innerRef={message} />
      <button type="submit" disabled={busy} className="min-h-11 rounded border px-4 py-2 font-medium">
        {busy ? t.working : t.unpublishButton}
      </button>
    </form>
  );
}

function ForkForm({ id, t, open }: { id: string; t: ProtocolStrings; open: (href: string) => void }) {
  const [notice, setNotice] = useState<Notice | null>(null);
  const [busy, setBusy] = useState(false);

  async function fork() {
    setBusy(true);
    setNotice(null);
    try {
      const res = await forkProtocol(id);
      if (res.data) {
        setNotice({ kind: "done", text: t.forkDone });
        open(`/protocols/${encodeURIComponent(String(res.data.id))}`);
      } else {
        setNotice({ kind: "error", text: problemOf(res, t) });
      }
    } catch {
      setNotice({ kind: "error", text: t.genericError });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <h3 id="fork-heading" className="text-lg font-semibold">
        {t.forkHeading}
      </h3>
      <p>{t.forkIntro}</p>
      <Message id="fork-error" notice={notice} />
      <button
        type="button"
        onClick={fork}
        disabled={busy}
        aria-describedby="fork-error"
        className="min-h-11 rounded border px-4 py-2 font-medium"
      >
        {busy ? t.working : t.forkButton}
      </button>
    </div>
  );
}

export function ProtocolActions({ id, protocol, t, open = goTo }: Props) {
  const [published, setPublished] = useState(protocol.published);
  // Kept here, because the unpublish form leaves the page when it succeeds.
  const [done, setDone] = useState({ text: "", n: 0 });
  // What the status region shows: cleared first and set on the next tick, so a repeated message is announced again.
  const [shown, setShown] = useState("");
  const heading = useRef<HTMLHeadingElement | null>(null);
  const change = (now: boolean) => (text: string) => {
    setPublished(now);
    setShown("");
    setDone((before) => ({ text, n: before.n + 1 }));
  };
  // The unpublish form unmounts with the focus inside it; the heading takes the focus over.
  useEffect(() => {
    if (done.n === 0) return;
    heading.current?.focus();
    const tick = setTimeout(() => setShown(done.text), 0);
    return () => clearTimeout(tick);
  }, [done]);
  return (
    <section aria-labelledby="share-heading" className="space-y-6">
      <h2 id="share-heading" ref={heading} tabIndex={-1} className="text-xl font-semibold">
        {t.shareHeading}
      </h2>
      <p>{published ? t.sharedNow : t.notSharedNow}</p>
      <p role="status" aria-live="polite" className="font-semibold">
        {shown}
      </p>
      <PublishForm id={id} protocol={protocol} t={t} onPublished={change(true)} />
      {published && (
        <>
          <UnpublishForm id={id} t={t} onUnpublished={change(false)} />
          <ForkForm id={id} t={t} open={open} />
        </>
      )}
    </section>
  );
}

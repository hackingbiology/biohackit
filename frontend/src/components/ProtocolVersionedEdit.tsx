// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { ProtocolForm, saveProblem } from "@/components/ProtocolForm";
import { ReasonAckFields, useReasonAck } from "@/components/ProtocolReasonAck";
import type { ProtocolStrings } from "@/lib/i18n";
import { changesOf, formOf, type FormState } from "@/lib/protocol-form";
import { patchProtocol, type Protocol } from "@/lib/protocols";

interface Props {
  protocol: Protocol;
  t: ProtocolStrings;
  /** Receives the protocol as saved; its `version` is the new history row. */
  onSaved: (saved: Protocol) => void;
}

/** Edit of an active or paused protocol: every save is a new version and needs a reason. */
export function ProtocolVersionedEdit({ protocol, t, onSaved }: Props) {
  const [status, setStatus] = useState("");
  const [start] = useState(() => formOf(protocol));
  const [saved, setSaved] = useState(start);
  const ra = useReasonAck(false);

  async function save(form: FormState): Promise<string | null> {
    const changes = changesOf(saved, form);
    if (Object.keys(changes).length === 0) {
      setStatus(t.nothingChanged);
      return null;
    }
    setStatus("");
    const key = JSON.stringify(changes);
    const res = await patchProtocol(String(protocol.id), { ...changes, ...ra.extras(key) });
    if (!res.data) {
      ra.refused(res.detail, key);
      return saveProblem(res, t);
    }
    setSaved(form);
    setStatus(t.savedVersion);
    ra.clear();
    onSaved(res.data);
    return null;
  }

  /** A statement captured for other changes must not stay on screen for these. */
  function edited(form: FormState): boolean {
    if (ra.askedKey === "" || JSON.stringify(changesOf(saved, form)) === ra.askedKey) return false;
    ra.reset();
    return true;
  }

  if (protocol.state !== "active" && protocol.state !== "paused") return null;
  return (
    <section aria-labelledby="versioned-heading" className="space-y-3">
      <h2 id="versioned-heading" className="text-xl font-semibold">
        {t.versionedHeading}
      </h2>
      <p>{t.versionedIntro}</p>
      <ProtocolForm
        start={start}
        baseline={saved}
        needsFirstDay
        t={t}
        submitLabel={t.saveVersionButton}
        onSubmit={save}
        status={status}
        idPrefix="ver"
        Heading="h3"
        onEdit={edited}
        check={() => ra.check(t.reasonRequired, "ver-reason")}
      >
        <ReasonAckFields state={ra} t={t} prefix="ver" errorId="pb-alert" />
      </ProtocolForm>
    </section>
  );
}

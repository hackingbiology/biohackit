// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { ProtocolForm, saveProblem } from "@/components/ProtocolForm";
import type { ProtocolStrings } from "@/lib/i18n";
import { changesOf, formOf, type FormState } from "@/lib/protocol-form";
import { patchProtocol, type Protocol } from "@/lib/protocols";

interface Props {
  protocol: Protocol;
  t: ProtocolStrings;
  /** Receives the saved draft, with the API's `missing` list. */
  onSaved: (saved: Protocol) => void;
}

/** In-place edit of a draft: PATCH with the changed fields only and no reason. Not offered after the draft is left. */
export function ProtocolDraftEdit({ protocol, t, onSaved }: Props) {
  const [status, setStatus] = useState("");
  const [start] = useState(() => formOf(protocol));
  const [saved, setSaved] = useState(start);

  async function save(form: FormState): Promise<string | null> {
    const changes = changesOf(saved, form);
    if (Object.keys(changes).length === 0) {
      setStatus(t.nothingChanged);
      return null;
    }
    setStatus("");
    const res = await patchProtocol(String(protocol.id), changes);
    if (!res.data) return saveProblem(res, t);
    setSaved(form);
    setStatus(t.saved);
    onSaved(res.data);
    return null;
  }

  if (protocol.state !== "draft") return null;
  return (
    <section aria-labelledby="edit-heading" className="space-y-3">
      <h2 id="edit-heading" className="text-xl font-semibold">
        {t.editHeading}
      </h2>
      <p>{t.editIntro}</p>
      <ProtocolForm start={start} t={t} submitLabel={t.saveButton} onSubmit={save} status={status} idPrefix="edit" Heading="h3" baseline={saved} />
    </section>
  );
}

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { ProductsStrings } from "@/lib/i18n";
import type { Reply } from "@/lib/products";

export interface Msg {
  text: string;
  signIn: boolean;
  id: number;
  /** A quiet message is announced without moving focus, so focus stays where the user is working. */
  quiet?: boolean;
}

/** The words for a refused request: sign-in for 401/403, fixed sentences for 404 and 429, the API's fields for a 400. */
export function problemText(t: ProductsStrings, res: Reply<unknown>): { text: string; signIn: boolean } {
  const said = (text: string, signIn = false) => ({ text: `${text} ${t.nothingChanged}`, signIn });
  if (res.status === 401 || res.status === 403) return said(t.signIn, true);
  if (res.status === 404) return said(t.notFound);
  if (res.status === 429) return said(t.tooMany);
  const given = Object.entries(res.fields).map(([key, message]) => `${t.fields[key] ?? key}: ${message}`);
  if (res.status === 400 && given.length > 0) return said(given.join(" "));
  return { text: t.saveError, signIn: false };
}

/** One message at a time; each new message is a new object, so the live region moves focus again. */
export function useNotice() {
  const [msg, setMsg] = useState<Msg | null>(null);
  const count = useRef(0);
  const say = (text: string, signIn = false, quiet = false) => {
    count.current += 1;
    setMsg({ text, signIn, id: count.current, quiet });
  };
  const clear = () => setMsg(null);
  return { msg, say, clear };
}

/** The one polite live region of an action. Focus moves to it when it gets a message (WCAG 3.3.1, 4.1.3). */
export function Notice({ t, msg }: { t: { signInLink: string }; msg: Msg | null }) {
  const ref = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    if (msg && !msg.quiet) ref.current?.focus();
  }, [msg]);
  return (
    <p ref={ref} role="status" tabIndex={-1} className="text-sm">
      {/* A quiet message is a new node each time, so the same words are announced again (WCAG 4.1.3). */}
      {msg?.quiet ? <span key={msg.id}>{msg.text}</span> : msg?.text}
      {msg?.signIn && (
        <>
          {" "}
          <Link href="/sign-in" className="underline underline-offset-4">
            {t.signInLink}
          </Link>
        </>
      )}
    </p>
  );
}

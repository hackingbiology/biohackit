// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { ReviewStrings } from "@/lib/i18n";
import type { Acted, Fetched } from "@/lib/protocols";

export type StaffLoad = "loading" | "ok" | "signedOut" | "forbidden" | "error";

/** Reads a staff list once; 401 and 403 are told apart, because a non-staff user is told so in words. */
export function useStaffList<T>(read: () => Promise<Fetched<T[]>>) {
  const [load, setLoad] = useState<StaffLoad>("loading");
  const [rows, setRows] = useState<T[]>([]);
  useEffect(() => {
    let live = true;
    read()
      .then((res) => {
        if (!live) return;
        if (res.data) {
          setRows(res.data);
          setLoad("ok");
        } else {
          setLoad(res.status === 401 ? "signedOut" : res.status === 403 ? "forbidden" : "error");
        }
      })
      .catch(() => {
        if (live) setLoad("error");
      });
    return () => {
      live = false;
    };
    // `read` is a module function; re-reading on its identity would loop.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return { load, rows, setRows };
}

/** What the page says about an answer that is not a success. */
export function problemText(res: Acted<unknown>, t: ReviewStrings): string {
  if (res.status === 400) return res.detail || t.failed;
  if (res.status === 401) return t.signIn;
  if (res.status === 403) return t.forbidden;
  if (res.status === 404) return t.notFound;
  if (res.status === 429) return t.tooMany;
  return t.failed;
}

/** One polite live region per action; `say` sets the text and moves focus to it. */
export function useMessage(id: string) {
  const [text, setText] = useState("");
  const ref = useRef<HTMLParagraphElement | null>(null);
  function say(next: string) {
    setText(next);
    queueMicrotask(() => ref.current?.focus());
  }
  return { id, text, ref, say };
}

export function Message({ state, t }: { state: ReturnType<typeof useMessage>; t: ReviewStrings }) {
  return (
    <>
      <p id={state.id} ref={state.ref} tabIndex={-1} role="status" aria-live="polite" className="font-semibold">
        {state.text}
      </p>
      {state.text === t.signIn && (
        <p>
          <Link href="/sign-in" className="underline">
            {t.signInLink}
          </Link>
        </p>
      )}
    </>
  );
}

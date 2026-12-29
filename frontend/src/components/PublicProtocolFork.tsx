// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getSession, isSignedOut } from "@/lib/allauth";
import type { LibraryStrings } from "@/lib/i18n";
import type { Acted } from "@/lib/protocols";
import { forkProtocol } from "@/lib/public-protocols";

type Session = "checking" | "signedOut" | "signedIn";

interface Props {
  id: string;
  l: LibraryStrings;
  /** Opens the new draft; a full load, because one shell serves every protocol id. */
  open?: (href: string) => void;
}

const goTo = (href: string): void => window.location.assign(href);

/** A failed session check leaves the button in place; the fork answer then says what happened. */
function useSession(): Session {
  const [session, setSession] = useState<Session>("checking");
  useEffect(() => {
    let live = true;
    getSession()
      .then((r) => live && setSession(isSignedOut(r) ? "signedOut" : "signedIn"))
      .catch(() => live && setSession("signedIn"));
    return () => {
      live = false;
    };
  }, []);
  return session;
}

function problemOf(res: Acted<unknown>, l: LibraryStrings): string {
  if (res.status === 401 || res.status === 403) return l.forkSessionEnded;
  if (res.status === 404) return l.forkNotFound;
  if (res.status === 429) return l.forkThrottled;
  return l.forkFailed;
}

/** Rendered only after the session check, so only in the browser: the address is read directly. */
function SignInLink({ l }: { l: LibraryStrings }) {
  const next = `${window.location.pathname}${window.location.search}`;
  return (
    <Link href={`/sign-in?next=${encodeURIComponent(next)}`} className="inline-flex min-h-11 items-center underline">
      {l.forkSignInLink}
    </Link>
  );
}

export function PublicProtocolFork({ id, l, open = goTo }: Props) {
  const session = useSession();
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const [needsSignIn, setNeedsSignIn] = useState(false);
  const [busy, setBusy] = useState(false);

  async function fork() {
    setBusy(true);
    setError("");
    setDone("");
    try {
      const res = await forkProtocol(id);
      if (res.data) {
        setDone(l.forkDone);
        open(`/protocols/${encodeURIComponent(String(res.data.id))}`);
      } else {
        setNeedsSignIn(res.status === 401 || res.status === 403);
        setError(problemOf(res, l));
      }
    } catch {
      setError(l.forkFailed);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="fork-heading" className="space-y-3">
      <h2 id="fork-heading" className="text-xl font-semibold">
        {l.forkHeading}
      </h2>
      <p>{l.forkIntro}</p>
      {/* Both live regions stay mounted, so what is put into them is announced. */}
      <p id="fork-error" role="alert" className="font-semibold text-red-800 dark:text-red-300">
        {error}
      </p>
      <p role="status" aria-live="polite">
        {session === "checking" ? l.checkingSession : done}
      </p>
      {session === "signedOut" && (
        <>
          <p>{l.forkSignIn}</p>
          <SignInLink l={l} />
        </>
      )}
      {session === "signedIn" && (
        <>
          <button
            type="button"
            onClick={fork}
            disabled={busy}
            aria-describedby="fork-error"
            className="min-h-11 rounded border px-4 py-2 font-medium"
          >
            {busy ? l.forkWorking : l.forkButton}
          </button>
          {needsSignIn && (
            <p>
              <SignInLink l={l} />
            </p>
          )}
        </>
      )}
    </section>
  );
}

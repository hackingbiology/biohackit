// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getSession, isSignedOut } from "@/lib/allauth";
import { fetchUsername } from "@/lib/username";

/**
 * Client-side sign-in guard (replaces the former server middleware, which a
 * static export cannot run). A signed-out visitor is sent to
 * /sign-in?next=<path and query>. If the session check itself fails (offline, server
 * down) the children render and their own data requests report the problem.
 * The server still verifies the session on every data request.
 *
 * A signed-in user who has no username yet is sent to
 * /welcome/username?next=<path and query> first (Q1095); the welcome page itself sets
 * allowMissingUsername. Failing to read the username never blocks the page.
 */
export function RequireSignIn({
  children,
  allowMissingUsername = false,
}: {
  children: React.ReactNode;
  allowMissingUsername?: boolean;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const [allowed, setAllowed] = useState(false);

  useEffect(() => {
    let live = true;
    // The query is kept too (/protocols/new?entry=…), when the address is already that of this page.
    const { pathname: shown, search } = window.location;
    const next = encodeURIComponent(shown === pathname ? pathname + search : pathname);
    getSession()
      .then(async (result) => {
        if (!live) return;
        if (isSignedOut(result)) {
          router.replace(`/sign-in?next=${next}`);
          return;
        }
        const state = allowMissingUsername
          ? null
          : await fetchUsername().catch(() => null);
        if (!live) return;
        if (state && state.username === null) {
          router.replace(`/welcome/username?next=${next}`);
        } else setAllowed(true);
      })
      .catch(() => live && setAllowed(true));
    return () => {
      live = false;
    };
  }, [pathname, router, allowMissingUsername]);

  return allowed ? <>{children}</> : null;
}

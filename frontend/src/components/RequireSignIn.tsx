// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getSession, isSignedOut } from "@/lib/allauth";

/**
 * Client-side sign-in guard (replaces the former server middleware, which a
 * static export cannot run). A signed-out visitor is sent to
 * /sign-in?next=<path>. If the session check itself fails (offline, server
 * down) the children render and their own data requests report the problem.
 * The server still verifies the session on every data request.
 */
export function RequireSignIn({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [allowed, setAllowed] = useState(false);

  useEffect(() => {
    let live = true;
    getSession()
      .then((result) => {
        if (!live) return;
        if (isSignedOut(result)) {
          router.replace(`/sign-in?next=${encodeURIComponent(pathname)}`);
        } else setAllowed(true);
      })
      .catch(() => live && setAllowed(true));
    return () => {
      live = false;
    };
  }, [pathname, router]);

  return allowed ? <>{children}</> : null;
}

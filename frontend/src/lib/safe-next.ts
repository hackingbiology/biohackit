// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

/**
 * The ?next= target set by RequireSignIn. Parsed like a browser would (a
 * backslash or tab can turn "/\\x" into another origin); only same-origin
 * targets are followed.
 */
export function safeNext(next: string | null, origin: string): string {
  if (!next) return "/today";
  try {
    const url = new URL(next, origin);
    if (url.origin !== origin) return "/today";
    // "/.//x" normalises to "//x", which router.push reads as another origin.
    const path = `/${url.pathname.replace(/^[/\\]+/, "")}`;
    return `${path}${url.search}${url.hash}`;
  } catch {
    return "/today";
  }
}


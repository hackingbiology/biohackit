// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Typed access to the routing rules the service worker uses (public/sw-routing.js).
import routing from "../../public/sw-routing.js";

export type RouteKind = "network-only" | "navigate" | "static";

export interface SwRequest {
  method: string;
  url: string;
  mode: string;
  hasAuthorization: boolean;
}

export const STATIC_CACHE: string = routing.STATIC_CACHE;
export const PRECACHE_URLS: string[] = routing.PRECACHE_URLS;

export function routeRequest(req: SwRequest, origin: string): RouteKind {
  return routing.route(req, origin) as RouteKind;
}

export function staticUrlsFromHtml(html: string): string[] {
  return routing.staticUrlsFromHtml(html) as string[];
}

/** Sign-out (Q503, defence in depth): delete every cache except the static one. */
export async function clearUserCaches(): Promise<void> {
  if (typeof caches === "undefined") return;
  const names = await caches.keys();
  await Promise.all(
    routing.staleCaches(names, [STATIC_CACHE]).map((n: string) => caches.delete(n)),
  );
}

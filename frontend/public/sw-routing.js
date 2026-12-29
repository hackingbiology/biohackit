// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Fetch-routing rules shared by sw.js (importScripts) and Jest (require).
// Plain script on purpose: a service worker cannot import TypeScript.
// Q503: an /api/ response, a non-GET request, a request to another origin and a
// request carrying an Authorization header are never written to a cache.
(function (root) {
  var VERSION = "v1";
  var CACHE_PREFIX = "biohack-";
  var STATIC_CACHE = CACHE_PREFIX + "static-" + VERSION;
  var PAGES_CACHE = CACHE_PREFIX + "pages-" + VERSION;
  var OFFLINE_URL = "/offline";
  var PRECACHE_URLS = [
    OFFLINE_URL,
    "/manifest.json",
    "/icons/icon-192.png",
    "/icons/icon-512.png",
    "/icons/icon-maskable-512.png",
  ];
  var NETWORK_ONLY_PREFIXES = ["/api/", "/_allauth/"];
  var STATIC_PREFIXES = ["/_next/static/", "/icons/"];

  /**
   * @param {{method: string, url: string, mode: string, hasAuthorization: boolean}} req
   * @param {string} origin
   * @returns {"network-only" | "navigate" | "static"}
   */
  function route(req, origin) {
    if (req.method !== "GET") return "network-only";
    var url = new URL(req.url);
    if (url.origin !== origin) return "network-only";
    if (req.hasAuthorization) return "network-only";
    var path = url.pathname;
    for (var i = 0; i < NETWORK_ONLY_PREFIXES.length; i++) {
      if (path.indexOf(NETWORK_ONLY_PREFIXES[i]) === 0) return "network-only";
    }
    if (req.mode === "navigate") return "navigate";
    if (path === "/manifest.json") return "static";
    for (var j = 0; j < STATIC_PREFIXES.length; j++) {
      if (path.indexOf(STATIC_PREFIXES[j]) === 0) return "static";
    }
    return "network-only";
  }

  /** A response may be stored only when it is a plain 200 that does not forbid storage. */
  function isStorable(res) {
    if (res.status !== 200 || res.redirected || res.type !== "basic") return false;
    var cc = (res.headers.get("Cache-Control") || "").toLowerCase();
    return cc.indexOf("no-store") === -1;
  }

  /** Names of our caches that are not in `keep`. */
  function staleCaches(names, keep) {
    return names.filter(function (n) {
      return n.indexOf(CACHE_PREFIX) === 0 && keep.indexOf(n) === -1;
    });
  }

  /** Distinct /_next/static/ paths referenced by an HTML document (so /offline can hydrate offline). */
  function staticUrlsFromHtml(html) {
    var found = html.match(/\/_next\/static\/[^"'\s\\<>()]+/g) || [];
    return found.filter(function (u, i) {
      return found.indexOf(u) === i;
    });
  }

  var api = {
    staticUrlsFromHtml: staticUrlsFromHtml,
    VERSION: VERSION,
    CACHE_PREFIX: CACHE_PREFIX,
    STATIC_CACHE: STATIC_CACHE,
    PAGES_CACHE: PAGES_CACHE,
    OFFLINE_URL: OFFLINE_URL,
    PRECACHE_URLS: PRECACHE_URLS,
    route: route,
    isStorable: isStorable,
    staleCaches: staleCaches,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.swRouting = api;
})(typeof self !== "undefined" ? self : this);

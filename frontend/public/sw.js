// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Service worker, written by hand (no dependency). The rules live in sw-routing.js.
importScripts("/sw-routing.js");

var R = self.swRouting;

// The /offline page is a client component: it needs its JS chunks to work offline.
function precacheChunks(cache) {
  return cache
    .match(R.OFFLINE_URL)
    .then(function (res) {
      return res ? res.text() : "";
    })
    .then(function (html) {
      return cache.addAll(R.staticUrlsFromHtml(html));
    });
}

self.addEventListener("install",function (event) {
  event.waitUntil(
    caches
      .open(R.STATIC_CACHE)
      .then(function (cache) {
        return cache.addAll(R.PRECACHE_URLS).then(function () {
          return precacheChunks(cache);
        });
      })
      .then(function () {
        return self.skipWaiting();
      }),
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches
      .keys()
      .then(function (names) {
        var old = R.staleCaches(names, [R.STATIC_CACHE, R.PAGES_CACHE]);
        return Promise.all(
          old.map(function (n) {
            return caches.delete(n);
          }),
        );
      })
      .then(function () {
        return self.clients.claim();
      }),
  );
});

function store(cacheName, request, response) {
  if (!R.isStorable(response)) return;
  var copy = response.clone();
  caches.open(cacheName).then(function (cache) {
    return cache.put(request, copy);
  });
}

function navigate(request) {
  return fetch(request)
    .then(function (response) {
      store(R.PAGES_CACHE, request, response);
      return response;
    })
    .catch(function () {
      return caches.match(request).then(function (hit) {
        return hit || caches.match(R.OFFLINE_URL);
      });
    });
}

function cacheFirst(request) {
  return caches.match(request).then(function (hit) {
    if (hit) return hit;
    return fetch(request).then(function (response) {
      store(R.STATIC_CACHE, request, response);
      return response;
    });
  });
}

self.addEventListener("fetch", function (event) {
  var request = event.request;
  var kind = R.route(
    {
      method: request.method,
      url: request.url,
      mode: request.mode,
      hasAuthorization: request.headers.has("Authorization"),
    },
    self.location.origin,
  );
  if (kind === "navigate") event.respondWith(navigate(request));
  else if (kind === "static") event.respondWith(cacheFirst(request));
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
/**
 * x03-mobile-experience d2: the hand-written service worker never stores an /api/
 * response, a non-GET request or a cross-origin request, and falls back to /offline.
 */
import { describe, expect, it, jest } from "@jest/globals";
import { readFileSync } from "fs";
import path from "path";
import { clearUserCaches, routeRequest, STATIC_CACHE } from "@/lib/sw-routing";

const publicDir = path.join(__dirname, "..", "..", "public");
const ORIGIN = "https://biohack.test";

type Handler = (event: unknown) => void;
type FakeRequest = { method: string; url: string; mode: string; headers: { has: (n: string) => boolean } };

function req(url: string, method = "GET", mode = "cors", auth = false): FakeRequest {
  return { method, url, mode, headers: { has: (n) => auth && n === "Authorization" } };
}

function okResponse() {
  const res = {
    status: 200,
    type: "basic",
    redirected: false,
    headers: { get: () => null },
    clone: () => res,
  };
  return res;
}

function loadWorker(fetchImpl: () => Promise<unknown>) {
  const handlers: Record<string, Handler> = {};
  const put = jest.fn(async () => undefined);
  const cache = {
    put,
    addAll: jest.fn(async () => undefined),
    match: jest.fn(async () => ({
      text: async () => '<script src="/_next/static/chunks/offline.js"></script>',
    })),
  };
  const fakeCaches = {
    open: jest.fn(async () => cache),
    match: jest.fn(async (r: FakeRequest | string) =>
      r === "/offline" ? "OFFLINE-PAGE" : undefined,
    ),
    keys: jest.fn(async () => [] as string[]),
    delete: jest.fn(async () => true),
  };
  const self: Record<string, unknown> = {
    location: { origin: ORIGIN },
    addEventListener: (type: string, h: Handler) => {
      handlers[type] = h;
    },
    skipWaiting: async () => undefined,
    clients: { claim: async () => undefined },
  };
  const importScripts = () => {
    self.swRouting = jest.requireActual(path.join(publicDir, "sw-routing.js"));
  };
  const code = readFileSync(path.join(publicDir, "sw.js"), "utf8");
  new Function("self", "caches", "importScripts", "fetch", code)(
    self,
    fakeCaches,
    importScripts,
    fetchImpl,
  );
  async function fetchEvent(request: FakeRequest): Promise<{ answered: boolean; value: unknown }> {
    let answer: Promise<unknown> | undefined;
    handlers.fetch({ request, respondWith: (p: Promise<unknown>) => (answer = p) });
    const value = answer ? await answer : undefined;
    await new Promise((r) => setTimeout(r, 0));
    return { answered: answer !== undefined, value };
  }
  return { put, fakeCaches, fetchEvent, handlers };
}

// scenario: mobile-experience::health-data-is-not-cached-by-default
describe("service worker never caches user data", () => {
  it("passes a GET /api/ response, a POST and another origin through without cache.put", async () => {
    const { put, fetchEvent } = loadWorker(async () => okResponse());
    const api = await fetchEvent(req(`${ORIGIN}/api/daily-log/today/`));
    const post = await fetchEvent(req(`${ORIGIN}/today`, "POST", "navigate"));
    const other = await fetchEvent(req("https://cdn.example/_next/static/a.js"));
    const auth = await fetchEvent(req(`${ORIGIN}/_next/static/a.js`, "GET", "cors", true));
    const allauth = await fetchEvent(req(`${ORIGIN}/_allauth/browser/v1/auth/session`));
    expect([api, post, other, auth, allauth].every((r) => !r.answered)).toBe(true);
    expect(put).not.toHaveBeenCalled();
  });

  it("stores a static asset and a navigation, but not a no-store page", async () => {
    const { put, fetchEvent } = loadWorker(async () => okResponse());
    await fetchEvent(req(`${ORIGIN}/_next/static/app.js`));
    await fetchEvent(req(`${ORIGIN}/docs`, "GET", "navigate"));
    expect(put).toHaveBeenCalledTimes(2);

    const noStore = { ...okResponse(), headers: { get: () => "private, no-store" } };
    const second = loadWorker(async () => noStore);
    await second.fetchEvent(req(`${ORIGIN}/today`, "GET", "navigate"));
    expect(second.put).not.toHaveBeenCalled();
  });

  it("routeRequest decides network-only for /api/, non-GET and cross-origin", () => {
    const base = { mode: "cors", hasAuthorization: false };
    expect(routeRequest({ ...base, method: "GET", url: `${ORIGIN}/api/x/` }, ORIGIN)).toBe("network-only");
    expect(routeRequest({ ...base, method: "PUT", url: `${ORIGIN}/icons/a.png` }, ORIGIN)).toBe("network-only");
    expect(routeRequest({ ...base, method: "GET", url: "https://x.example/icons/a.png" }, ORIGIN)).toBe("network-only");
    expect(routeRequest({ ...base, method: "GET", url: `${ORIGIN}/icons/a.png` }, ORIGIN)).toBe("static");
  });

  it("sign-out deletes every cache except the static one", async () => {
    const del = jest.fn(async () => true);
    Object.assign(globalThis, {
      caches: {
        keys: async () => [STATIC_CACHE, "biohack-pages-v1", "biohack-old"],
        delete: del,
      },
    });
    await clearUserCaches();
    expect(del.mock.calls.map((c) => (c as unknown[])[0]).sort()).toEqual(["biohack-old", "biohack-pages-v1"]);
    delete (globalThis as { caches?: unknown }).caches;
  });
});

// scenario: mobile-experience::offline-start-shows-the-offline-page
describe("service worker offline fallback", () => {
  it("answers a failed navigation with the cached /offline page", async () => {
    const { fetchEvent } = loadWorker(async () => {
      throw new TypeError("Failed to fetch");
    });
    const res = await fetchEvent(req(`${ORIGIN}/labs/new`, "GET", "navigate"));
    expect(res.value).toBe("OFFLINE-PAGE");
  });

  it("pre-caches /offline and the manifest icons on install and drops old caches on activate", async () => {
    const { handlers, fakeCaches } = loadWorker(async () => okResponse());
    let wait: Promise<unknown> = Promise.resolve();
    handlers.install({ waitUntil: (p: Promise<unknown>) => (wait = p) });
    await wait;
    const cache = await fakeCaches.open.mock.results[0].value;
    const urls = (cache as { addAll: jest.Mock }).addAll.mock.calls[0][0] as string[];
    expect(urls).toEqual(expect.arrayContaining(["/offline", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/icon-maskable-512.png"]));
    const second = (cache as { addAll: jest.Mock }).addAll.mock.calls[1][0];
    expect(second).toEqual(["/_next/static/chunks/offline.js"]);

    fakeCaches.keys.mockResolvedValue(["biohack-static-v0", STATIC_CACHE, "other-app"]);
    handlers.activate({ waitUntil: (p: Promise<unknown>) => (wait = p) });
    await wait;
    expect(fakeCaches.delete).toHaveBeenCalledWith("biohack-static-v0");
    expect(fakeCaches.delete).not.toHaveBeenCalledWith("other-app");
    expect(fakeCaches.delete).not.toHaveBeenCalledWith(STATIC_CACHE);
  });
});

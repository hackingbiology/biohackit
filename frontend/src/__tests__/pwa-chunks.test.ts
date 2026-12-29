// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
/**
 * x03-mobile-experience d2: the /offline page's JS chunks are pre-cached so it
 * can hydrate offline.
 */
import { describe, expect, it } from "@jest/globals";
import { staticUrlsFromHtml } from "@/lib/sw-routing";

// scenario: mobile-experience::offline-start-shows-the-offline-page
describe("offline page chunks", () => {
  it("extracts distinct /_next/static paths from HTML", () => {
    const html =
      '<script src="/_next/static/chunks/a.js"></script><link href="/_next/static/css/b.css"><script src="/_next/static/chunks/a.js">';
    expect(staticUrlsFromHtml(html)).toEqual([
      "/_next/static/chunks/a.js",
      "/_next/static/css/b.css",
    ]);
    expect(staticUrlsFromHtml("<p>none</p>")).toEqual([]);
  });
});

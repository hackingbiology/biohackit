// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
/**
 * x03-mobile-experience d1: every icon the web manifest names exists,
 * is a PNG of the declared size, and a separate maskable 512 px icon is listed.
 */
import { describe, it, expect } from "@jest/globals";
import { readFileSync, existsSync } from "fs";
import path from "path";

const publicDir = path.join(__dirname, "..", "..", "public");
const manifest = JSON.parse(readFileSync(path.join(publicDir, "manifest.json"), "utf8"));

type Icon = { src: string; sizes: string; purpose: string };

function pngSize(file: string): string {
  const buf = readFileSync(file);
  expect(buf.subarray(1, 4).toString("ascii")).toBe("PNG");
  return `${buf.readUInt32BE(16)}x${buf.readUInt32BE(20)}`;
}

describe("web manifest icons", () => {
  it.each((manifest.icons as Icon[]).map((i) => [i.src, i.sizes] as [string, string]))(
    "%s exists with size %s",
    (src: string, sizes: string) => {
      const file = path.join(publicDir, src);
      expect(existsSync(file)).toBe(true);
      expect(pngSize(file)).toBe(sizes);
    },
  );

  it("lists 192 and 512 any icons and a separate maskable 512 icon", () => {
    const has = (sizes: string, purpose: string) =>
      (manifest.icons as Icon[]).some((i) => i.sizes === sizes && i.purpose === purpose);
    expect(has("192x192", "any")).toBe(true);
    expect(has("512x512", "any")).toBe(true);
    expect(has("512x512", "maskable")).toBe(true);
  });
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// Every text exists in the three languages (#705). A new group of texts is found by itself.
import { expect, test } from "@jest/globals";
import { readdirSync, readFileSync } from "fs";
import { join } from "path";
import * as about from "@/lib/about-strings";
import * as catalog from "@/lib/catalog-strings";
import * as drafts from "@/lib/drafts-strings";
import * as i18n from "@/lib/i18n";
import * as planner from "@/lib/planner-strings";
import * as start from "@/lib/start-strings";
import * as taking from "@/lib/taking-strings";

type Texts = Record<string, unknown>;
const SRC = join(__dirname, "..");
// Same word in the languages, or only a name and values.
const SAME = new Set([
  "AI", "Backend", "Frontend", "Commit", "HIIT", "Cardio", "E-mail", "Email", "Marker", "Baseline",
  "Demo", "PhenoAge", "{name} {version} — {url}", "{field}: {old} → {new}",
]);

const SAME_IN_ITALIAN = new Set(["Password", "Link", "Dose", "In {unit}: {value}"]);

const groups = Object.entries({ ...i18n, ...about, ...catalog, ...drafts, ...planner, ...start, ...taking }).filter(([name]) => /Strings$/.test(name)) as unknown as [
  string,
  Record<string, Texts>,
][];

function flat(value: unknown, path = ""): [string, string][] {
  if (typeof value === "string") return [[path, value]];
  if (value === null || typeof value !== "object") return [];
  return Object.entries(value).flatMap(([key, inner]) => flat(inner, `${path}.${key}`));
}
const holders = (text: string) => (text.match(/\{\w+\}/g) ?? []).sort();
const isText = (path: string) => !/\.(lang|href)$/.test(path);

test("the groups of texts are found", () => {
  expect(groups.length).toBeGreaterThan(25);
});

test.each(groups)("%s is complete in Italian and Chinese", (_name, byLocale) => {
  const en = flat(byLocale.en);
  for (const locale of ["it", "zh"]) {
    const other = new Map(flat(byLocale[locale]));
    expect([...other.keys()]).toEqual(en.map(([path]) => path));
    for (const [path, text] of en) {
      const translated = other.get(path) ?? "";
      if (path.endsWith(".lang")) expect(translated).toBe(locale);
      if (!isText(path)) continue;
      expect(translated.trim()).not.toBe("");
      expect([path, holders(translated)]).toEqual([path, holders(text)]);
      if (!SAME.has(text) && !(locale === "it" && SAME_IN_ITALIAN.has(text))) expect(`${locale}${path}: ${translated}`).not.toBe(`${locale}${path}: ${text}`);
    }
  }
});

test("no page or component is fixed to one language", () => {
  const files = ["app", "components"].flatMap((dir) =>
    (readdirSync(join(SRC, dir), { recursive: true }) as string[])
      .filter((name) => name.endsWith(".tsx"))
      .map((name) => join(SRC, dir, name)),
  );
  const fixed = files.filter((file) => /Strings\.(en|it|zh)\b|pickLocale\("|<main lang="en"/.test(readFileSync(file, "utf8")));
  expect(fixed).toEqual([]);
});

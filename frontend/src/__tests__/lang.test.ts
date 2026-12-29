// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { describe, expect, it } from "@jest/globals";
import { langAttr } from "@/lib/lang";

describe("langAttr", () => {
  it("keeps real language codes", () => {
    expect(langAttr("it")).toBe("it");
    expect(langAttr("zh-Hans")).toBe("zh-Hans");
    expect(langAttr("fil")).toBe("fil");
  });

  it("drops free text, including one-word language names", () => {
    for (const v of ["Italian words", "Italian", "English", "", null, undefined]) {
      expect(langAttr(v)).toBeUndefined();
    }
  });
});

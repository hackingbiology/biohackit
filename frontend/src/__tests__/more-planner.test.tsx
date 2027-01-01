// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// The way in to the planner from More: the link has the words of the title of the page it opens.
import { afterEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen } from "@testing-library/react";
import MorePage from "@/app/more/page";
import { moreStrings, type Locale } from "@/lib/i18n";
import { plannerStrings } from "@/lib/planner-strings";

const LOCALES: Locale[] = ["en", "it", "zh"];

afterEach(() => {
  jest.restoreAllMocks();
});

test.each(LOCALES)("More leads to the planner, after lab completeness (%s)", async (locale) => {
  jest.spyOn(window.navigator, "languages", "get").mockReturnValue([locale]);
  render(<MorePage />);
  await screen.findByRole("heading", { level: 1, name: moreStrings[locale].title });
  expect(screen.getByRole("link", { name: plannerStrings[locale].title })).toHaveAttribute("href", "/planner");
  const addresses = screen.getAllByRole("link").map((link) => link.getAttribute("href"));
  expect(addresses.indexOf("/planner")).toBe(addresses.indexOf("/labs/completeness") + 1);
});

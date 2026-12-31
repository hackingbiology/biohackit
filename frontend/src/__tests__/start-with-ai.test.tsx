// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { expect, jest, test } from "@jest/globals";
import { fireEvent, render, screen } from "@testing-library/react";
import data from "@/content/ai-start.json";
import { StartWithAi } from "@/components/StartWithAi";
import { startStrings } from "@/lib/start-strings";

const en = startStrings.en;

test("every AI of the facts has its words in each language, and no other", () => {
  const ids = data.clients.map((c) => c.id).sort();
  for (const t of Object.values(startStrings)) expect(Object.keys(t.clients).sort()).toEqual(ids);
});

test("the copy holds the instructions, and says that it is done", async () => {
  const writeText = jest.fn<(text: string) => Promise<void>>().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  render(<StartWithAi />);
  fireEvent.click(screen.getByRole("button", { name: en.copyButton }));
  expect(await screen.findByText(en.copied)).toBeTruthy();
  expect(writeText.mock.calls[0][0]).toContain("biohackit-draft/1");
});

test("when the copy is refused the text is there to select", async () => {
  const writeText = jest.fn<(text: string) => Promise<void>>().mockRejectedValue(new Error("no"));
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  render(<StartWithAi />);
  fireEvent.click(screen.getByRole("button", { name: en.copyButton }));
  expect(await screen.findByText(en.copyFailed)).toBeTruthy();
  expect(document.activeElement).toBe(screen.getByLabelText(en.readLabel));
});

test("another AI changes link and advice", () => {
  render(<StartWithAi />);
  fireEvent.click(screen.getByRole("radio", { name: "DeepSeek" }));
  expect(screen.getByRole("link", { name: "Open DeepSeek" }).getAttribute("href")).toBe("https://chat.deepseek.com/");
  expect(screen.getByText(en.clients.deepseek.tip)).toBeTruthy();
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { InstallPrompt } from "@/components/InstallPrompt";
import OfflinePage from "@/app/offline/page";

beforeEach(() => localStorage.clear());

function fireInstallEvent(): Event & { prompt: jest.Mock } {
  const e = Object.assign(new Event("beforeinstallprompt", { cancelable: true }), {
    prompt: jest.fn(async () => undefined),
  });
  act(() => {
    window.dispatchEvent(e);
  });
  return e;
}

test("the install prompt dismissed once does not show again after reload", async () => {
  const first = render(<InstallPrompt />);
  fireInstallEvent();
  await userEvent.click(screen.getByRole("button", { name: "Do not show again" }));
  expect(screen.queryByRole("button", { name: "Install" })).toBeNull();
  first.unmount();

  render(<InstallPrompt />);
  const again = fireInstallEvent();
  expect(again.defaultPrevented).toBe(true);
  expect(screen.queryByRole("button", { name: "Install" })).toBeNull();
});

test("Install calls the browser prompt", async () => {
  render(<InstallPrompt />);
  const e = fireInstallEvent();
  await userEvent.click(screen.getByRole("button", { name: "Install" }));
  expect(e.prompt).toHaveBeenCalled();
});

// scenario: mobile-experience::offline-start-shows-the-offline-page
test("the offline page says the connection is missing", () => {
  render(<OfflinePage />);
  expect(screen.getByRole("heading", { name: "You are offline" })).toBeInTheDocument();
  expect(screen.getByText(/Pages you already opened/)).toBeInTheDocument();
});

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { afterEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { settingsStrings, usernameStrings } from "@/lib/i18n";

jest.doMock("next/navigation", () => ({
  useRouter: () => ({ replace: jest.fn(), push: jest.fn() }),
  usePathname: () => "/settings",
}));

type Reply = { status: number; body: unknown };
let patches: unknown[] = [];

function backend(
  patch: Reply,
  get: Reply = { status: 200, body: { username: "bob", suggestion: null } },
) {
  patches = [];
  global.fetch = jest.fn(async (input: unknown, init?: { method?: string; body?: string }) => {
    const url = String(input);
    let r: Reply;
    if (init?.method === "PATCH") {
      patches.push(JSON.parse(String(init.body)));
      r = patch;
    } else if (url.includes("/api/services/")) {
      r = { status: 200, body: { email: "file", ai: "not_configured", ocr: "not_configured" } };
    } else if (url.includes("/auth/session")) {
      r = { status: 200, body: { meta: { is_authenticated: true } } };
    } else r = get;
    return { ok: r.status < 400, status: r.status, json: async () => r.body };
  }) as unknown as typeof fetch;
}

async function open() {
  const Page = (await import("@/app/settings/page")).default;
  render(<Page />);
  const input = await screen.findByLabelText(usernameStrings.en.label);
  await waitFor(() => expect(input).toHaveValue("bob"));
  return input;
}

afterEach(() => {
  jest.restoreAllMocks();
});

describe("settings page", () => {
  // scenario: accounts-and-profiles::override-later
  test("shows the current username and changes it", async () => {
    backend({ status: 200, body: { username: "robert" } });
    const input = await open();
    expect(screen.getByTestId("current-username")).toHaveTextContent("bob");
    fireEvent.change(input, { target: { value: " robert " } });
    fireEvent.click(screen.getByRole("button", { name: settingsStrings.en.save }));
    await waitFor(() =>
      expect(screen.getByTestId("current-username")).toHaveTextContent("robert"),
    );
    expect(patches).toEqual([{ username: "robert" }]);
    expect(screen.getByRole("status")).toHaveTextContent(
      `${settingsStrings.en.saved} robert`,
    );
  });

  // scenario: self-contained-runtime::offline-desktop
  test("lists the optional services and says AI and OCR are not configured", async () => {
    backend({ status: 200, body: { username: "robert" } });
    await open();
    const list = await screen.findByTestId("services-list");
    expect(list).toHaveTextContent(settingsStrings.en.mailKinds.file);
    expect(list).toHaveTextContent(`${settingsStrings.en.aiLabel}: not configured`);
    expect(list).toHaveTextContent(`${settingsStrings.en.ocrLabel}: not configured`);
  });

  test.each(["taken", "email"] as const)("shows a %s refusal next to the field", async (code) => {
    backend({ status: 400, body: { code, detail: "x" } });
    const input = await open();
    fireEvent.change(input, { target: { value: "Alice" } });
    fireEvent.click(screen.getByRole("button", { name: settingsStrings.en.save }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      usernameStrings.en.problems[code],
    );
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input.getAttribute("aria-describedby")).toContain("username-error");
    expect(screen.getByTestId("current-username")).toHaveTextContent("bob");
  });

  test("marks the English fallback text as English on an Italian page", async () => {
    Object.defineProperty(window.navigator, "languages", {
      value: ["it-IT"],
      configurable: true,
    });
    backend({ status: 200, body: { username: "robert" } });
    const Page = (await import("@/app/settings/page")).default;
    render(<Page />);
    const heading = await screen.findByRole("heading", { level: 1 });
    expect(heading.parentElement).toHaveAttribute("lang", "en");
    expect(screen.getByTestId("current-username").closest("p")).toHaveAttribute("lang", "en");
    expect(screen.getByRole("button", { name: settingsStrings.en.save })).toHaveAttribute(
      "lang",
      "en",
    );
  });

  test("shows a loading text, then 'could not load' (not 'not set yet') when the read fails", async () => {
    backend({ status: 200, body: {} }, { status: 500, body: {} });
    const Page = (await import("@/app/settings/page")).default;
    render(<Page />);
    expect(screen.getByTestId("current-username")).toHaveTextContent(settingsStrings.en.loading);
    await waitFor(() =>
      expect(screen.getByTestId("current-username")).toHaveTextContent(
        settingsStrings.en.loadFailed,
      ),
    );
    expect(screen.queryByText(settingsStrings.en.none)).toBeNull();
  });

  test("says 'not set yet' only when the API answered username null", async () => {
    backend({ status: 200, body: {} }, { status: 200, body: { username: null, suggestion: "x" } });
    const Page = (await import("@/app/settings/page")).default;
    render(<Page />);
    await waitFor(() =>
      expect(screen.getByTestId("current-username")).toHaveTextContent(settingsStrings.en.none),
    );
  });
});

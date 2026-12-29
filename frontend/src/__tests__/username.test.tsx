// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { afterEach, beforeEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { usernameStrings } from "@/lib/i18n";

const replace = jest.fn();
let mockPath = "/today";

jest.doMock("next/navigation", () => ({
  useRouter: () => ({ replace, push: jest.fn() }),
  usePathname: () => mockPath,
}));

type Reply = { status: number; body: unknown };

/** Answers the session check, GET and PATCH of /api/me/username. */
function backend(replies: { username?: Reply; patch?: Reply }) {
  global.fetch = jest.fn(async (input: unknown, init?: { method?: string }) => {
    const url = String(input);
    const r: Reply = url.includes("/auth/session")
      ? { status: 200, body: { meta: { is_authenticated: true } } }
      : init?.method === "PATCH"
        ? (replies.patch ?? { status: 200, body: {} })
        : (replies.username ?? { status: 401, body: {} });
    return { ok: r.status < 400, status: r.status, json: async () => r.body };
  }) as unknown as typeof fetch;
}

async function chooser() {
  return (await import("@/app/welcome/username/page")).default;
}

beforeEach(() => {
  replace.mockClear();
  mockPath = "/today";
  window.history.pushState({}, "", "/welcome/username?next=%2Flabs%2Fnew");
});
afterEach(() => {
  jest.restoreAllMocks();
});

describe("username guard", () => {
  // scenario: accounts-and-profiles::e-mail-sign-in-without-username
  test("a signed-in user without a username is sent to the chooser first", async () => {
    backend({ username: { status: 200, body: { username: null, suggestion: null } } });
    const { RequireSignIn } = await import("@/components/RequireSignIn");
    render(<RequireSignIn>secret</RequireSignIn>);
    await waitFor(() =>
      expect(replace).toHaveBeenCalledWith("/welcome/username?next=%2Ftoday"),
    );
    expect(screen.queryByText("secret")).toBeNull();
  });

  test("a user with a username, or an unreadable answer, sees the page", async () => {
    backend({ username: { status: 200, body: { username: "bob", suggestion: null } } });
    const { RequireSignIn } = await import("@/components/RequireSignIn");
    const first = render(<RequireSignIn>secret</RequireSignIn>);
    expect(await screen.findByText("secret")).toBeInTheDocument();
    first.unmount();
    backend({ username: { status: 500, body: {} } });
    render(<RequireSignIn>secret</RequireSignIn>);
    expect(await screen.findByText("secret")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  // scenario: accounts-and-profiles::e-mail-sign-in-without-username
  test("the page sign-up lands on (/onboarding) reaches the chooser first", async () => {
    mockPath = "/onboarding";
    backend({ username: { status: 200, body: { username: null, suggestion: null } } });
    const Layout = (await import("@/app/onboarding/layout")).default;
    render(<Layout>secret</Layout>);
    await waitFor(() =>
      expect(replace).toHaveBeenCalledWith("/welcome/username?next=%2Fonboarding"),
    );
    expect(screen.queryByText("secret")).toBeNull();
  });

  test("the chooser's own guard does not send the user back", async () => {
    backend({ username: { status: 200, body: { username: null, suggestion: null } } });
    const { RequireSignIn } = await import("@/components/RequireSignIn");
    render(<RequireSignIn allowMissingUsername>secret</RequireSignIn>);
    expect(await screen.findByText("secret")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("username page", () => {
  // scenario: accounts-and-profiles::social-sign-in
  test("is pre-filled with the suggestion and can be changed", async () => {
    backend({
      username: { status: 200, body: { username: null, suggestion: "bob2" } },
      patch: { status: 200, body: { username: "robert" } },
    });
    const Page = await chooser();
    render(<Page />);
    const input = await screen.findByLabelText(usernameStrings.en.label);
    await waitFor(() => expect(input).toHaveValue("bob2"));
    fireEvent.change(input, { target: { value: "robert" } });
    fireEvent.click(screen.getByRole("button", { name: usernameStrings.en.save }));
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/labs/new"));
  });

  // scenario: accounts-and-profiles::e-mail-sign-in-without-username
  test.each(["en", "it", "zh"] as const)("shows a taken name in %s", async (lang) => {
    jest.spyOn(navigator, "languages", "get").mockReturnValue([lang]);
    backend({
      username: { status: 200, body: { username: null, suggestion: null } },
      patch: { status: 400, body: { code: "taken", detail: "x" } },
    });
    const Page = await chooser();
    render(<Page />);
    const input = await screen.findByLabelText(usernameStrings[lang].label);
    fireEvent.change(input, { target: { value: "Alice" } });
    fireEvent.click(screen.getByRole("button", { name: usernameStrings[lang].save }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      usernameStrings[lang].problems.taken,
    );
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(replace).not.toHaveBeenCalled();
  });

  test("shows a generic message when the answer is not understood", async () => {
    backend({
      username: { status: 200, body: { username: null, suggestion: null } },
      patch: { status: 500, body: {} },
    });
    const Page = await chooser();
    render(<Page />);
    const input = await screen.findByLabelText(usernameStrings.en.label);
    fireEvent.change(input, { target: { value: "alice" } });
    fireEvent.click(screen.getByRole("button", { name: usernameStrings.en.save }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      usernameStrings.en.problems.unknown,
    );
  });
});

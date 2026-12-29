// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { afterEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { Component, type ReactNode } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { demoStrings } from "@/lib/i18n";

const notFoundMock = jest.fn(() => {
  throw new Error("NEXT_NOT_FOUND");
});

const pushMock = jest.fn();
const loginMock = jest.fn(async (..._args: unknown[]) => true);

jest.doMock("@/lib/demo", () => ({
  ...(jest.requireActual("@/lib/demo") as object),
  demoLogin: (...args: unknown[]) => loginMock(...args),
}));

jest.doMock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: jest.fn() }),
  usePathname: () => "/demo",
  notFound: () => notFoundMock(),
}));

const PERSONAS = [
  { display_name: "self-tracker", username: "u1", password: "pw1" },
  { display_name: "other", username: "u2", password: "pw2" },
];

class NotFoundBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? "not-found" : this.props.children;
  }
}

async function page() {
  return (await import("@/app/demo/page")).default;
}
async function signUp() {
  return (await import("@/app/(auth)/sign-up/page")).default;
}
async function banner() {
  return (await import("@/components/DemoBanner")).DemoBanner;
}

function backend(demo: boolean) {
  global.fetch = jest.fn(async () =>
    demo
      ? { ok: true, status: 200, json: async () => PERSONAS }
      : { ok: false, status: 404, json: async () => ({}) },
  ) as unknown as typeof fetch;
}

function setLanguage(lang: string) {
  jest.spyOn(navigator, "languages", "get").mockReturnValue([lang]);
  jest.spyOn(navigator, "language", "get").mockReturnValue(lang);
}

afterEach(() => {
  jest.restoreAllMocks();
  notFoundMock.mockClear();
});

describe("demo mode pages", () => {
  // scenario: product-walkthrough::enter-as-a-persona
  test("choosing a persona fills the sign-in fields", async () => {
    backend(true);
    const DemoPage = await page();
    render(<DemoPage />);
    fireEvent.click(await screen.findByRole("button", { name: /other/ }));
    expect(screen.getByLabelText("Username")).toHaveValue("u2");
    expect(screen.getByLabelText("Password")).toHaveValue("pw2");
  });

  // scenario: product-walkthrough::enter-as-a-persona
  test("signing in as a persona routes to /today", async () => {
    backend(true);
    const DemoPage = await page();
    render(<DemoPage />);
    fireEvent.click(await screen.findByRole("button", { name: /other/ }));
    fireEvent.click(screen.getByRole("button", { name: demoStrings.en.signIn }));
    await waitFor(() => expect(pushMock).toHaveBeenCalledWith("/today"));
    expect(loginMock).toHaveBeenCalledWith("u2", "pw2");
  });

  // scenario: product-walkthrough::no-demo-page-on-a-real-instance
  test("the page is the 404 page outside demo mode", async () => {
    backend(false);
    jest.spyOn(console, "error").mockImplementation(() => undefined);
    const DemoPage = await page();
    render(
      <NotFoundBoundary>
        <DemoPage />
      </NotFoundBoundary>,
    );
    expect(await screen.findByText("not-found")).toBeInTheDocument();
    await waitFor(() => expect(notFoundMock).toHaveBeenCalled());
  });

  // scenario: product-walkthrough::banner-on-every-page
  test.each(["en", "it", "zh"] as const)("banner in %s is a status region", async (lang) => {
    setLanguage(lang);
    backend(true);
    const DemoBanner = await banner();
    render(<DemoBanner />);
    const region = await screen.findByRole("status");
    expect(region).toHaveTextContent(demoStrings[lang].banner);
  });

  // scenario: product-walkthrough::banner-on-every-page
  test("no banner outside demo mode", async () => {
    backend(false);
    const DemoBanner = await banner();
    const { container } = render(<DemoBanner />);
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  // scenario: product-walkthrough::sign-up-closed-in-demo-mode
  test("sign-up form is replaced by a notice in demo mode", async () => {
    backend(true);
    const SignUpPage = await signUp();
    render(<SignUpPage />);
    expect(await screen.findByRole("status")).toHaveTextContent(
      demoStrings.en.signUpClosed,
    );
    expect(screen.queryByLabelText("Email")).toBeNull();
  });
});

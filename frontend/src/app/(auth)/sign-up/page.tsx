// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import SignInForm from "@/components/SignInForm";
import { useDemoPersonas } from "@/lib/demo";
import { demoStrings, pickLocale } from "@/lib/i18n";

// Sign-up and sign-in are one flow (m00b): a verified email code or provider
// login creates the account on first use, then onboarding shows how to start with an AI.
export default function SignUpPage() {
  const router = useRouter();
  const [lang, setLang] = useState<string>("en");
  useEffect(() => setLang(navigator.language), []);
  const demo = useDemoPersonas();
  if (demo === undefined) return null;
  return (
    <main className="flex min-h-screen items-center justify-center p-8">
      {demo ? (
        <p role="status" className="text-sm">
          {demoStrings[pickLocale(lang)].signUpClosed}
        </p>
      ) : (
        <SignInForm lang={lang} onSignedIn={() => router.push("/onboarding")} />
      )}
    </main>
  );
}

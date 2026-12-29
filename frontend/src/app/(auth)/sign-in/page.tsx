// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { safeNext } from "@/lib/safe-next";
import SignInForm from "@/components/SignInForm";

function nextPath(): string {
  const next = new URLSearchParams(window.location.search).get("next");
  return next ? safeNext(next, window.location.origin) : "/today";
}

export default function SignInPage() {
  const router = useRouter();
  const [lang, setLang] = useState<string>("en");
  useEffect(() => setLang(navigator.language), []);
  return (
    <main className="flex min-h-screen items-center justify-center p-8">
      <SignInForm lang={lang} onSignedIn={() => router.push(nextPath())} />
    </main>
  );
}

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { navStrings, pickLocale } from "@/lib/i18n";

export function BottomNav() {
  return <NavLinks pathname={usePathname()} />;
}

export function NavLinks({ pathname }: { pathname: string | null }) {
  const t = navStrings[pickLocale("en")];
  const current = pathname === "/today";
  return (
    <nav
      aria-label={t.label}
      className="fixed inset-x-0 bottom-0 z-10 border-t border-slate-200 bg-background dark:border-slate-700"
    >
      <ul className="flex flex-wrap justify-center">
        <li>
          <Link
            href="/today"
            aria-current={current ? "page" : undefined}
            className="inline-flex min-h-12 min-w-16 items-center justify-center px-2 text-sm font-semibold underline-offset-4 aria-[current=page]:underline"
          >
            {t.today}
          </Link>
        </li>
        <li>
          <Link
            href="/substances"
            aria-current={pathname === "/substances" ? "page" : undefined}
            className="inline-flex min-h-12 min-w-16 items-center justify-center px-2 text-sm font-semibold underline-offset-4 aria-[current=page]:underline"
          >
            {t.substances}
          </Link>
        </li>
        <li>
          <Link
            href="/nutrition"
            aria-current={pathname === "/nutrition" ? "page" : undefined}
            className="inline-flex min-h-12 min-w-16 items-center justify-center px-2 text-sm font-semibold underline-offset-4 aria-[current=page]:underline"
          >
            {t.nutrition}
          </Link>
        </li>
        <li>
          <Link
            href="/exercise"
            aria-current={pathname === "/exercise" ? "page" : undefined}
            className="inline-flex min-h-12 min-w-16 items-center justify-center px-2 text-sm font-semibold underline-offset-4 aria-[current=page]:underline"
          >
            {t.exercise}
          </Link>
        </li>
        <li>
          <Link
            href="/settings"
            aria-current={pathname === "/settings" ? "page" : undefined}
            className="inline-flex min-h-12 min-w-16 items-center justify-center px-2 text-sm font-semibold underline-offset-4 aria-[current=page]:underline"
          >
            {t.settings}
          </Link>
        </li>
      </ul>
    </nav>
  );
}

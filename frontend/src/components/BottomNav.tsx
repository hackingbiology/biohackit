// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useBrowserLocale } from "@/lib/browser-locale";
import { navStrings } from "@/lib/i18n";

export function BottomNav() {
  return <NavLinks pathname={usePathname()} />;
}

const LINKS = [
  { href: "/today", key: "today" },
  { href: "/nutrition", key: "nutrition" },
  { href: "/exercise", key: "exercise" },
  { href: "/more", key: "more" },
] as const;

// Four links in one row: 4 x 4rem fits 320 px, so the bar keeps the 3rem height the layout reserves (WCAG 2.4.11).
export function NavLinks({ pathname }: { pathname: string | null }) {
  const locale = useBrowserLocale();
  const t = navStrings[locale];
  return (
    <nav
      lang={locale}
      aria-label={t.label}
      className="fixed inset-x-0 bottom-0 z-10 border-t border-slate-200 bg-background dark:border-slate-700"
    >
      <ul className="flex flex-nowrap justify-around">
        {LINKS.map(({ href, key }) => (
          <li key={href} className="min-w-0 flex-1">
            <Link
              href={href}
              aria-current={pathname === href ? "page" : undefined}
              className="flex min-h-12 items-center justify-center px-1 text-sm font-semibold underline-offset-4 aria-[current=page]:underline"
            >
              {t[key]}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

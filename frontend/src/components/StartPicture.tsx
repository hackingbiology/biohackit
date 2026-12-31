// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

/** Small drawings of the steps. Decorative: the words beside them say the same. */
const DRAWINGS = {
  copy: "M14 10h22v28H14zM20 18h10M20 24h10M20 30h6M28 4h18v28h-6",
  open: "M16 4h28v40H16zM16 11h28M16 37h28M24 24h12M30 18v12",
  paste: "M8 8h44v26H26l-10 8v-8H8zM16 17h28M16 25h18",
  show: "M8 12h18v26H8zM12 18h10M34 12h18v26H34zM38 19h10M38 25h10M38 31h6M17 6l4-3 4 3M39 42l4 3 4-3",
  check: "M12 8h36v20H30l-8 8v-8H12zM22 14v8M28 12v12M34 15v6M40 13v10",
  finish: "M8 8h44v32H8zM8 18h44M8 29h44M34 8v32M39 13l2 2 5-5M39 23l2 2 5-5M39 34l2 2 5-5",
} as const;

export type Step = keyof typeof DRAWINGS;

export function StartPicture({ step }: { step: Step }) {
  return (
    <svg viewBox="0 0 60 48" aria-hidden="true" className="h-14 w-[4.4rem] shrink-0 text-teal-700 dark:text-teal-300">
      <path d={DRAWINGS[step]} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

/**
 * A value for the HTML `lang` attribute, only when it is a well-formed BCP 47
 * tag (WCAG 3.1.2); free text such as "Italian words" gives undefined.
 */
export function langAttr(value: string | null | undefined): string | undefined {
  if (!value) return undefined;
  try {
    const canonical = Intl.getCanonicalLocales(value)[0];
    // A real language code has a 2-3 letter primary subtag; 5-8 letter words
    // such as "Italian" are structurally valid BCP 47 but not language codes.
    return canonical && /^[a-z]{2,3}(-|$)/i.test(canonical) ? canonical : undefined;
  } catch {
    return undefined;
  }
}

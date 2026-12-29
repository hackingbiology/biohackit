// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Canary of the mobile gate. It is never part of the app: tools/mobile/mobile_gate.py
// copies it into its scratch copy as /mobile-gate-canary and stops when the gate does
// not report the three faults below. Do not fix them.

const tiny = { width: 12, height: 12, padding: 0, border: 0 };

export default function MobileGateCanary() {
  return (
    <main>
      <h1>Mobile gate canary</h1>
      {/* Fault 1: wider than every gated viewport, so the page scrolls sideways. */}
      <div style={{ width: 900, height: 8 }} />
      {/* Fault 2: two 12×12 px buttons side by side, too small and too close. */}
      <div style={{ display: "flex" }}>
        <button type="button" aria-label="First small target" style={tiny} />
        <button type="button" aria-label="Second small target" style={tiny} />
      </div>
      {/* Fault 3: a form control without a label (axe rule `label`). */}
      <input type="text" />
    </main>
  );
}

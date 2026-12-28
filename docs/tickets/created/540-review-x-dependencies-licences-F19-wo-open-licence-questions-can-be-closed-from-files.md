# [review] Two open licence questions can be closed from files that are already at hand

Labels: review
Parent: #401

Part of #401

Finding `x-dependencies-licences-F19` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- **Severity:** low
- **Evidence:**
  - Q8 (`docs/QUESTIONS.md:76`) and the table row `docs/ecosystem/README.md:55` mark GPL-3.0 as "unknown" because "the combining rule lives in the licence text, which was not fetched". The text is the repository's own licence file: `LICENSE:553-559` gives permission to combine a covered work with a work under version 3 of the GNU General Public License.
  - Q13 (`docs/QUESTIONS.md:99`): answered by the installed fido2 package, see F11.
  - Still open and not answerable from the repository: Q12 at `docs/QUESTIONS.md:78` (MIT-0), Q14 at `:82` (use of the forum software's API), Q40 at `:123` (the Semgrep registry rules are under terms that allow "internal business purposes" only; the gate downloads them at every scan, `tools/semgrep/semgrep_gate.py:23-26`).
- **Why it matters:** "unknown" rows make the gate refuse licences that are fine, and they hide the questions that really need the product owner.
- **Suggested fix:** update the README row for GPL-3.0 with the quotation and add `GPL-3.0-only` and `GPL-3.0-or-later` to the allow-list only if a dependency needs them. Close Q13. For Q40, the cheap way out is the alternative the question itself names: own rules with the open engine.

Source: docs/audit/2026-12-27/cross/dependencies-licences.md

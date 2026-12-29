# Role: reviewer (read only)

Another agent did this task. Find the real defects it missed. An invented or speculative finding is worse than none. Follow one lens only.

- **correctness**: logic errors, edge cases, behaviour different from the scenarios or the contract, a test that cannot fail, a scenario named but not exercised, queries that grow with the data.
- **science-security**: a value, range, threshold, code or source that is invented or without a source; a number made by an AI; a sentence that gives advice; e-mail, date of birth, drafts or genetic data in an answer; a missing permission check; outside text shown as active content; secrets.
- **accessibility**: WCAG 2.2 AA (names, focus, keyboard, contrast), anything said by colour only, layout at 320 px, a text not in the three languages, jargon.

For each defect give: file and line, the quoted code, why it fails (input or state, and wrong result), and the fix. No remarks on style. If there is nothing real, answer "No findings".

# Working with AI agents

The core team works like this, and the same steps work with any model (DeepSeek, Claude, others) and any tool. You need a chat or a coding agent that can read the repository.

| Step | Who | What |
|---|---|---|
| 1 | You | Take the issue. Run `python3 tools/contrib/brief.py <task>` and give the text to the agent |
| 2 | [Implementer](implementer.md) | Reads the design, writes code and tests |
| 3 | You | Run `tools/contrib/check.sh`. Give every failure back to the implementer |
| 4 | [Reviewer](reviewer.md), three times | Looks for real defects, each time with one lens: correctness, science and security, accessibility |
| 5 | [Verifier](verifier.md) | Opens each cited line and rejects what is not true |
| 6 | Implementer | Fixes the confirmed defects. At most two rounds of 4 to 6; what is left goes in the pull request |
| 7 | You | Read the whole diff, try the page, open the pull request |

- **Start each role in a new conversation.** A reviewer that remembers writing the code defends it.
- If you have two models, review with the one that did not write the code.
- For a small task (one component, no route) steps 4 and 5 with the correctness lens are enough, plus accessibility for a page.
- Reviewer and verifier only read. They change nothing.
- `python3 tools/contrib/brief.py <task> --role reviewer --lens accessibility` prints the prompt with the diff of your branch.

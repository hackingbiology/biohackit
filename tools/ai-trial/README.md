# Trial: onboarding with your own AI

Ticket [#718](https://github.com/hackingbiology/biohackit/issues/718). A test bench to learn what each AI can really do with our MCP service. It is not part of the site: no account, own data file, one secret address per tester.

## For the tester
Use the products you have at home, at least 5, and one lab report. Cover names and addresses. What you show goes to the company of your AI, and the drafts stay in the trial until you delete them.

1. Open your page. It shows the address for your AI.
2. **Claude**: from a computer, Settings → Connectors → Add custom connector, paste the address. Then use the phone. **ChatGPT Plus or Pro**: from a computer, turn on Developer mode, then Plugins → + → Add custom MCP server; authentication: none. **Other AIs**: copy the [instructions](../../skills/biohackit/SKILL.md), and at the end paste the result in the page.
3. Write: "Let's record what I take in biohack.it".
4. Do the same 5 products in the ways your AI offers:

| Round | How |
|---|---|
| A | photos, front and back, and you answer by voice (dictation) |
| B | one recorded video, one product at a time, front and back |
| C | live voice or live video, talking while you show the products |
| D | only talking, no picture |

5. After each round: check every number with the box in your hand, confirm or discard, answer the questions at the bottom of the page.
6. At the end write DELETE.

**The most important thing to note:** a wrong number that you almost did not see.

## Results
One line per round. "Not tried" stays "not tried".

| AI and plan | Device | Round | Products | Minutes | Voice or video could use biohack.it | Card shown, button works | Wrong numbers | Not noticed | Stopped where |
|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | |

## To run it
Python 3.12 with `mcp==2.4.1` (MIT). `TRIAL_DIR` holds `testers.json` (`{"name": "secret"}`) and the data file, outside the repository. `TRIAL_URL` is the public https address; the server listens on 127.0.0.1:18810.

    python -m pytest tools/ai-trial
    TRIAL_DIR=... TRIAL_URL=https://... python tools/ai-trial/server.py

The log keeps which AI called which tool and when, never a value.

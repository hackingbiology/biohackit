# Asking several AIs, always in the same way

**The AIs look for sources and show where they disagree. They never decide a number.** A value enters the catalog only from its source, read again ([#719](https://github.com/hackingbiology/biohackit/issues/719)).

1. `python3 ranges/ask/ask.py prompt hematocrit` prints the question: same words for every AI, by kind of value, region, sex, age, disease, medicine and supplement. Paste it in a new chat.
2. `… save hematocrit "Gemini 4 …" web < answer.txt` keeps the answer with AI, day and fingerprint of the question. Write `web` if it could search, `memory` if not.
3. `… compare hematocrit --open` refuses rows whose numbers are not in their quotation, looks for each quotation in the page it names, and puts all answers beside our checked rows.

**To be fair and repeatable:** new chat each time; nobody is told the values we already have; three times for each AI; the same markers again every six months, to see what changed. Agreement between AIs is not a proof: they learn from the same pages.

**Which AIs.** Claude, ChatGPT, Gemini, Mistral, Qwen, DeepSeek with web search. Longevity Grok (Insilico Medicine with David Sinclair, [#713](https://github.com/hackingbiology/biohackit/issues/713)) needs an xAI account; what it says is not Sinclair's opinion. MedGemma has open weights and could run without web search: useful to compare what a medical model remembers, not to find sources.

## First trial, 2026-12-31
Hematocrit, for which we had already read the sources. Claude Haiku 5.5 and Sonnet 5.5, one answer for each way. It is small: it tests the method, it does not rank the AIs.

| | Result |
|---|---|
| Numbers invented | none; without web both answered "not found" instead of guessing |
| Found by itself | the limit of 54% during testosterone therapy, the same as ours, and a second one in the same guideline: over 48% before starting, 50% at high altitude. **To be read in the source** |
| Missed | the Chinese and the Nordic standards, which exist, also after the question said where to look |
| Did not search at all | Sonnet, both times |
| Two runs of the same AI | different US intervals, from different pages |
| Quotation found by the program in its page | 2 of 6 in one run, 0 of 2 in the other; some sites refuse programs |

**Lesson:** good for finding leads and situations, weak for official standards of China and Europe. "Not found" by an AI does not mean that nothing exists.

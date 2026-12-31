# MVP 1 — First release

Status: part 1a of 5, written 2026-12-31. Ticket: #715 (approved by Fabio on 2026-12-30). Overview in Italian: `docs/review/mvp1-overview.md`.

This part holds the scope, the visibility rule, the task list and the design of the reference data. The screens come in parts 1b to 1e (`tasks.md`, "Writing").

## Why
People who take supplements, medicines or peptides often have some lab reports and cannot say what to check, how often and why. #715 asks for one answer: the person says what they take and gives their tests; the site shows how their indicators are, and a plan in which every line has a reason and a source.

Most of the software exists. The data do not: on 2026-12-30 staging held no indicator, no unit, no range and no rule (#715, section 5). Without them every page is empty.

## Goal
By 20 January 2027 a new person, on a phone, goes from the first access to their plan in less than 10 minutes, with 5 products and 15 blood values. Same data, same plan. What the site does not know is written on the page.

## What is in
1. **Reference data:** the 40 indicators and 51 substances listed in #715, with ranges and monitoring rules (`design.md`).
2. **Five steps:** about me, what I take, my tests, my picture, my plan with a page to print.
3. **The person's own AI** (MCP and skill file), **PDF, photos and spoken accounts**. They are core and ship in the same release (#715, sections D, E, G, H, I). Entry by hand always stays possible.
4. **Needs:** the person or their AI says what is missing; the team decides.
5. **The trial:** invented people first, then 5 to 10 invited people.

## Who can see the data: an exception to Q2608 and s02
Q2608 and the change `s02-radical-openness` make everything public. For the trial Fabio decided otherwise (2026-12-30, `docs/QUESTIONS.md`):
- a person's data are visible to that person only;
- the person may choose to share them with the whole initial group, and may stop;
- nothing is public.

The requirement is in `specs/accounts-and-profiles/spec.md`. While the trial lasts it wins over s02, and over the public pages of M03, M05 and M09. The defaults are Q2845 to Q2848. Public reference data (catalog, ranges, rules) are not a person's data and stay public.

## What stays out
- Daily diary and adherence, calendar, grouped draws, appointments, studies on oneself, genetics, stock, community, wearables, training log, public pages.
- The second group of 20 indicators (#715, section C), and rules for substances outside the 51. Those can be recorded; the plan says that rules are missing for them.
- Advice to start, stop or change a dose, and any diagnosis.

## Depends on
| From | What | State on 2026-12-31 |
|---|---|---|
| e01 | the catalog and its links; t8 loads them on staging | t8 open |
| m01 | units, codes, ranges: tables exist, no rows | seed files open |
| m02 | lab entry and its pages | exist |
| m05 | s1, then s2 (the contract, before b1); a1, a2, b1 to b5, b10: typed schedule, rules, plan | open |
| m09 | a2, a3, a4, f4: done by the outside contributor | outside prerequisites, never tasks here |
| m11c | agent access | a draft without tasks (Q2866) |
| s01, s02 | export, erasure, acceptance | open |

Before any real person enters: a legal opinion and an https address (#715). `docs/ROADMAP.md` also asks for M08 first (Q2849).

## Rules that do not bend
- No indicator, code, range, interval or source is typed from memory. A missing one is shown as missing.
- A plan is computed by code. No AI model is called to compute it.
- No paid AI call runs on the site until its monthly limit is in `docs/QUESTIONS.md`.
- What an AI sends is a draft until the person confirms it. Needs are untrusted text and never start work by themselves.

## If we are late
Cut in this order, and never the checks on data: spoken exercise programme, ready multivitamin cards, biological age, number of substances with rules (`docs/review/mvp1-overview.md`).

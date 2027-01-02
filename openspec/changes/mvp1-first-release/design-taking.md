# MVP 1 design — What I take (c1b, the part needed by 1.3 part 1)

This is the "What I take" design that task 1.3 part 1 needs. About me and My tests stay in c1b. Open choices are questions with their default (Q4197 to Q4206). Requirements: `specs/protocols/spec.md`. Contract: `openspec/contracts/m03/api.json`, `GET /api/protocols/taking/`.

## 1. What part 1 does
One page, `/taking`, shows what a signed-in person takes now, from all their protocols, and adds up what the labels of their products declare for a day. It only reads: no table, no migration, no AI.

**Part 2** adds, changes and stops something from the page. Until then the page sends the person to the protocol.

## 2. Where each thing comes from
| Shown | Source |
|---|---|
| what is taken on a day | the version in effect on that day (`timeline.version_on`) |
| in use, paused | the state in that version: `active` or `paused`. A draft has no version and a completed protocol is over: both are left out |
| first day | `timeline.started_day`: the first day, in the unbroken stretch of versions that hold the substance (`entry_day`), on which the protocol was active and it had started. A change of dose does not move it, and neither does a later pause (Q4197). For the first day that the person gave, see below |
| dose, schedule text, rhythm | the intervention as stored. Without a typed rhythm only the person's own words are shown; without either, the rhythm is "Not given". A dose per body weight never gets an absolute amount |
| product, substance | the person's own product; the substance of the catalog they chose, with its catalog entries that have a page |
| total a day | `ingredient_totals.py`: label amount of one unit × units a day |

An item is named by its protocol and its position in the version in effect, as elsewhere (#426). The answer holds codes only, no sentence (#447).

**The first day that the person gave** (`cadence_start`, "First day" in the form) and the first day of this page:
- While it is after the day asked, the item stays in the list with that day as its first day, and it is not counted (`not_started`): `/today` does not ask for it either (Q4205).
- Once it has come, with the protocol active on it, it is the first day, if the substance was not taken before it in the same stretch of versions.
- When it comes during a pause, nothing is in use on that day. After the pause, the first day is the day on which the protocol is active again. Until then, the item is among the paused ones with the day that the person gave: the day it is planned from, not a day on which it was taken. Something added during a pause without a first day shows, until then, the day it was added (Q4205).
- Given again with a change of dose, it does not move the day on which the substance was first taken.
- When it is earlier than the version that holds the substance, the first day stays that of the version (Q4206).

## 3. The total
- It covers the items in use. Paused items add nothing.
- Amounts are added only when the unit is written in the same way. `mg` and `ug` stay two amounts; nothing is converted.
- Each amount shows its parts: product, units a day, amount in one unit, protocol.
- Two substances stay two lines, also when one is part of the other: fish oil and omega-3 (Q4198).
- "Units a day" is the number the person declared. For something not taken every day, the page says that the total is that of a day on which it is taken (Q4199).

What is not counted is named, with the first reason that holds:

| Code | When |
|---|---|
| `not_started` | the first day that the person gave has not come yet (Q4205) |
| `as_needed` | taken only when needed (Q4200) |
| `no_product` | no product is linked, or it is no longer there |
| `no_units_per_day` | the units a day are not declared |
| `no_ingredients` | nothing of the product's label is recorded (Q4201) |
| `no_label_amount` | the label gives no amount for one ingredient, which is named; the other ingredients count |

## 4. The page
In this order: "In use", "Paused", "Total a day, from the labels", "Not in the total". Links to the protocol, to `/products` and to the catalog entry, when they exist. Entrances: `/today` and `/protocols`. The day is that of the person's device, as on `/today` (Q4202).

| State | The page says |
|---|---|
| loading | so |
| failed | we could not load this, with "Try again" |
| signed out | so, with a link to sign in that comes back here |
| nothing in use | so, with a link to `/protocols/new`; what is paused is still listed, and there is no total |
| no product linked | there is nothing to add up, and why for each item. It does not offer to link a product, because no page can do it yet (Q4203) |
| a reason this page does not know | its code |

Words, in English, Italian and Chinese, in `frontend/src/lib/taking-strings.ts`. The page says that the total is what the labels declare and not a recommended dose. It gives no advice and no limit, and compares the total with nothing. No meaning rests on colour. Controls are at least 44 px high.

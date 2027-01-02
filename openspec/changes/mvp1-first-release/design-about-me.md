# MVP 1 design — About me (c1b part 1)

The first part of the step "About me": date of birth, sex, height. Requirement: "About me holds date of birth, sex and height" in `specs/accounts-and-profiles/spec.md`. Contract: `/api/me/about` in `openspec/contracts/m00/api.json`. Open choices: Q4147 to Q4157.

## 1. What is in and what waits
| Datum | State |
|---|---|
| date of birth, sex, height | here; the columns are already in `Profile`, no migration |
| weight, waist, blood pressure | wait for their verified codes (task 0.2 part 2b) |
| ethnicity | waits for a closed list with a source |
| link from "Your date of birth is not known" in the planner | part 2, because another lane edits that page |

## 2. Who uses each field
| Field | Read by |
|---|---|
| date of birth | `backend/dashboards/subject.py`: the age in completed years, for the ranges and the rules of the plan |
| sex | the same; "Prefer not to say" counts as not known in the plan (Q3529) |
| height | only the list of missing data on the Nutrition page; no range and no rule |

The reason shown beside each field says this, and nothing more.

## 3. The route
`GET` and `PATCH /api/me/about`, signed in, always the row of the caller: no address names another person. Both answer the three fields. Not given is `null`, and the empty text for the sex, as in `/api/auth/me/`.

`PATCH` changes only the keys that are sent, all or nothing. `null` clears a field; for the sex the empty text does too. The first problem is answered with `400`, `code` and `field`:

| Code | When | `field` |
|---|---|---|
| `not_an_object` | the body is a list, a text, a number or `null` | empty |
| `unknown_field` | a key that is not one of the three | the key, at most 60 characters |
| `not_text` | a number, a list and so on, or a text with a NUL or half a character | the field |
| `date_invalid` | not year-month-day, or a day that does not exist | `date_of_birth` |
| `date_in_future` | after today in UTC | `date_of_birth` |
| `sex_unknown` | not one of the values of `Sex` | `sex` |
| `height_invalid` | not digits with at most one point, or zero | `height_cm` |
| `height_does_not_fit` | more than four digits before the point or one after it: the column holds no more, and nothing is rounded | `height_cm` |

There is no limit of age or height, because none has a source. Rate limit: scope `about_me`, per person, for both methods together.

**Accounts without a profile.** Registration and every sign-up of allauth create a `Profile` (`RegisterSerializer.create`, `ensure_profile`). `createsuperuser` does not. For such an account `GET` answers three empty fields, and the first `PATCH` that sends a field creates the row with `ensure_profile`.

The public profile and `/api/auth/me/` do not change (Q3680).

## 4. The page `/about-me`
Title "About me". Linked from `/more` (first) and from `/settings`. Words in English, Italian and Chinese: `frontend/src/lib/about-strings.ts`.

| Part | Content |
|---|---|
| Intro | every field can be left empty |
| Who sees it | during the trial, only the person. On a demo site, in its place: everybody shares these accounts, do not write your own data. Only the `404` of `/api/demo/personas` means "not a demo": after any other failure the page says that it could not check, and asks not to write one's own data if it is a demo |
| Date of birth | date field of the browser, with the reason |
| Sex | list: Not given, Female, Male, Intersex, Other, Prefer not to say, with the reason |
| Height | text, in centimetres, with the reason; a comma is read as a point |
| Save | sends only the fields that changed |

| State | What the person sees |
|---|---|
| loading | "Loading…" |
| load failed, too many requests | the reason and "Try again"; no form, so nothing is overwritten unseen |
| signed out | sent to the sign-in page; when it happens later, a message with the link to sign in |
| nothing given | "You have not given anything yet." above the form |
| saved | "Saved." in a status region; the form shows what is stored |
| nothing changed | "Nothing to save: no field was changed.", without a request |
| refused value | the reason beside its field, which is marked as invalid |
| other refusal, too many requests | the reason above the button; nothing was changed |
| no answer | we do not know if it was saved; saving again is safe, and sends all three fields |

After an error what was typed stays, and the focus goes to the message; after a save it goes to "Saved.", and after a "Try again" that works to the first field. Controls are at least 44 px high. A date that the browser cannot read is refused on the page: the browser gives an empty text for it, which would otherwise clear the field.

No sentence tells the person what their data mean, and no AI is called.

## 5. Demo data
Each persona of `data/demo/personas.json` has an invented `about`: date of birth, sex, height and the synthetic provenance. `_persona_user` stores it at each load. A visitor can change the shared persona, so that the page can be tried on staging; the next load puts the invented values back. The mark "synthetic" is in the file and in the banner of the demo site: `DemoProvenance` has no link to a profile, and adding one needs a migration.

## 6. AI entry
Not affected. `skills/biohackit/SKILL.md` already asks for sex, year of birth and height, and a drafted profile still cannot be confirmed (4.2b2).

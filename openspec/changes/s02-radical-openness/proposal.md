# S02 — Everything is public

Decided by Fabio on 2026-12-29 (Q2608, Q2609): what a person records on biohack.it is public, and no single item can be hidden. The project does not want to be in the position of having to protect data. This change removes the option to withhold an item, which exists since M03, and puts one clear acceptance in front of the first personal datum.

## What changes
1. Publishing a protocol offers no item to hide. The key `withheld_items` leaves the API, the page and the table.
2. A protocol is public as soon as it leaves `Draft`, with every later version. Publish and unpublish as separate actions go away; a person who does not want a protocol to be read deletes it (Q2612).
3. One acceptance at onboarding, before any personal datum is stored. Without it a person can read the site and cannot record (Q2611).
4. Public pages, exports, agents and open data have one rule: everything except the list below.

## What stays out of every public answer
E-mail address, credentials and sessions, date of birth (the age is shown), the owner's unfinished drafts. Genomic data stay out until their own consent exists (`genomics`, M10).

## What this does not remove
Health data keep their legal duties also when they are public: an explicit and revocable acceptance, export, erasure, a contact for requests. The text of the acceptance is read by a lawyer before real users are admitted.

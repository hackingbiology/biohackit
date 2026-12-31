# [X05] load_demo fails after the usernames of two personas were swapped
Labels: autodev, bug
Milestone: X05 Product walkthrough
Parent: #297

Goal: `load_demo` resets the three personas at every start, whatever was changed before.
Found: 2026-12-31, x05 b3b part 1 (Q3299). In demo mode a visitor can no longer do this (403), so it needs a change made with demo mode off or by an operator. With demo mode off, sign in as `self-tracker` and change the username to another one; sign in as `n-of-1-researcher` and take `self-tracker`; run `load_demo` again: `IntegrityError` on `accounts_user_username_ci_unique`, because `_persona_user` in `backend/demo/load.py` sets the names one user at a time. The site still starts, but the personas are not reset any more.
Spec refs: x05-product-walkthrough, requirement "Demo dataset is loaded into demo users".
Acceptance: a test makes the two changes with demo mode off, runs `load_demo` and finds the three personas with their own names and the same counts; the same for a persona whose e-mail address was changed.

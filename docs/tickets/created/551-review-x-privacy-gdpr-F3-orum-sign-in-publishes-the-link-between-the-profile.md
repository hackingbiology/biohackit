# [review] Forum sign-in publishes the link between the profile and the forum identity at once, with no way to remove it

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F3` of the review of 27 Dec 2026. Severity given by the reviewer: **medium**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** Medium.

**Evidence**
- On a forum sign-up or sign-in the code creates a public `SocialHandle` with the forum username and profile URL without asking: `backend/accounts/social.py:23-36`, wired to three signals at `:39-53`.
- The profile's public slug is derived from the forum handle: `backend/accounts/social.py:11-20` (called with the handle at `:24`).
- The adapter's own comment says the username is left unset "so they keep or change it before it becomes public" (`backend/accounts/adapters.py:15-17`). The slug and the handle are already public at that point (F1), so the choice comes too late.
- Changing the username later updates only `User.username` (`backend/accounts/views.py:112-128`); `Profile.display_name` and the `SocialHandle` stay. The spec says the username "SHALL be how the user is shown publicly" (`openspec/changes/x05-product-walkthrough/specs/accounts-and-profiles/spec.md:4`).
- No API or page lets the owner delete or hide a social handle (`backend/accounts/urls.py:7-17`).
- The main spec asks to "strongly invite" the user to link identities (`openspec/specs/accounts-and-profiles/spec.md:45-51`), and one scenario says the profile "gets" the handle on forum sign-up (`:81-85`). An invitation and an automatic link are different things.
- The forum payload is kept with the real name and e-mail next to the handle: `backend/accounts/providers/discourse_connect/provider.py:64-71`. The e-mail is already stored on the user, and the name has no use in the code. For the other providers the stored payload is whatever the sign-in library keeps by default (not checked per provider).
- The provider's name is also passed on as a common field (`backend/accounts/providers/discourse_connect/provider.py:73-79`), and the sign-in library copies it into the account's first-name and last-name columns (library behaviour, read in the installed package, not run). No code under `backend/` reads those columns and they are not in the account's own view (`backend/accounts/serializers.py:60-65`), so a real name can be stored that the person can neither see nor remove.

**Why it matters**
A forum account carries years of posts. Linking it publicly to a health profile is the user's decision to make, and one they must be able to reverse. Keeping two public identifiers that drift apart also makes it hard for the person to know under which name they are visible.

**Suggested fix**
1. Do not create the handle or derive the slug automatically. Pre-fill and ask, as the username step already does.
2. Let the owner remove a handle. Remove it when the sign-in link is disconnected.
3. Use one public identifier: make the profile address follow the chosen username, or drop `display_name`.
4. Store only what is used from a provider payload (the provider's user id, and the handle for the suggestion).

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md

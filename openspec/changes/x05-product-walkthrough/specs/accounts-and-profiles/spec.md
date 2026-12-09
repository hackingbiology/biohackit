## ADDED Requirements

### Requirement: Every user has a chosen username
Every account SHALL have a unique username (Fabio 2026-12-09, Q1095). After the first sign-in by e-mail, the user SHALL choose it before continuing. After a social sign-in, it SHALL be pre-filled from the provider's handle (made unique if taken) and the user MAY override it, then and later from the profile settings. A username SHALL be case-insensitively unique, never an e-mail address, and SHALL be how the user is shown publicly. Demo personas SHALL have usernames too, and the demo sign-in SHALL use them.

#### Scenario: E-mail sign-in without username
- **WHEN** a user signs in for the first time by e-mail and has no username
- **THEN** the app asks for a username before any other page, and refuses one that is taken (ignoring case) or looks like an e-mail address

#### Scenario: Social sign-in
- **WHEN** a user signs in for the first time with a social provider whose handle is free
- **THEN** the username is pre-filled with that handle and the user can keep or change it

#### Scenario: Override later
- **WHEN** a signed-in user changes the username in the profile settings to a free one
- **THEN** the new username is saved and shown on public pages

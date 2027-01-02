# Accounts API

Endpoints under `/api/` for registration, sign-in tokens and profiles. Source: `backend/accounts/views.py`, `backend/accounts/serializers.py`, `backend/accounts/urls.py`. Token lifetimes are in `SIMPLE_JWT` in `backend/biohackit/settings.py`: access 15 minutes, refresh 7 days. Account erasure (`/api/auth/me/erase/`) is documented in `docs/api-labs.md`.

## `POST /api/auth/register/`

Open to anyone (no credentials needed). Creates an account and its profile in one transaction.

```json
{
  "email": "required, must not belong to another account (compared ignoring case)",
  "password": "required, checked by Django's password validators",
  "display_name": "optional, a slug of at most 50 characters, must be unused; default user-<id>"
}
```

- `201` with the new account: `id`, `email`, `is_public` and `profile` (see `GET /api/auth/me/`).
- `400` with the field errors (invalid email, email in use, weak password, display name taken or not a slug). Nothing is stored.

## `POST /api/auth/token/`

Open to anyone. The simplejwt `TokenObtainPairView`: send `email` and `password`; the answer is `200` with `access` and `refresh` tokens. Wrong credentials: `401`. The access token goes in the `Authorization: Bearer ...` header of every other endpoint.

## `POST /api/auth/token/refresh/`

Open to anyone. The simplejwt `TokenRefreshView`: send `refresh`; the answer is `200` with a new `access` token. An invalid or expired refresh token: `401`. Whether a new refresh token is returned is unknown from the repository code read here (`ROTATE_REFRESH_TOKENS` is false).

## `GET /api/auth/me/`

Authenticated (JWT, or the browser session cookie). Returns the caller's account: `id`, `email`, `username` (null until chosen), `is_public` and `profile` with `username`, `display_name`, `date_of_birth`, `sex`, `ethnicity`, `height_cm`, `is_public` and `social_handles` (each `platform`, `handle`, `url`). Without valid credentials: `401`.

## `GET /api/me/username`

Authenticated (JWT, or the browser session cookie). Returns `username` (null until the user has chosen one) and `suggestion`: while `username` is null and the user signed in through a provider that gave a handle, a free username made from that handle (a number is added when the handle is taken), otherwise null. Without valid credentials: `401` or `403`.

## `PATCH /api/me/username`

Authenticated. Send `username`; the answer is `200` with the saved `username`. Rules (`backend/accounts/usernames.py`): 3 to 30 letters, digits, dots, underscores or hyphens, starting with a letter or digit; never an e-mail address; unique ignoring case (keeping your own name, in any case, is allowed). A refusal is `400` with `code` (`empty`, `email`, `length`, `characters` or `taken`) and a plain-English `detail`; the web app shows the translated text for the code. Social sign-in pre-fills the username from the provider handle, and this endpoint is how the user overrides it. Public profiles show the username, never the e-mail address. In demo mode a demo account cannot change its username, because all visitors share it: `403`, nothing changed.

## `GET /api/me/about`

Authenticated (JWT, or the browser session cookie). Date of birth, sex and height of the caller, and of nobody else (`backend/accounts/about.py`). Without valid credentials: `401`.

```json
{ "date_of_birth": "1990-01-31", "sex": "F", "height_cm": "170.5" }
```

`date_of_birth` and `height_cm` are `null`, and `sex` is the empty text, when they were not given. `sex` is `M`, `F`, `I` (intersex), `X` (other) or `N` (prefer not to say, which is an answer). The height is a decimal written as text. An account without a profile gets the three empty fields.

The age (from the date of birth) and the sex are used by the ranges of a result and by the rules of the plan. No range and no rule uses the height.

## `PATCH /api/me/about`

Authenticated. Send one or more of the three fields: only those change, all or nothing. `null` clears a field; the empty text clears the sex too. The answer is `200` with the three fields as stored.

A refusal is `400` with `code` and `field`, and nothing is changed: `not_an_object` (`field` is empty), `unknown_field`, `not_text`, `date_invalid` (not `YYYY-MM-DD`, or a day that does not exist), `date_in_future` (after today in UTC), `sex_unknown`, `height_invalid` (not a plain number greater than zero) and `height_does_not_fit` (more than four digits, or more than one decimal: nothing is rounded). There is no limit of age or height, because none has a source. A body that is not JSON gets `400` with `detail`; a browser session without a CSRF token gets `403`.

Both methods share one limit for each person, 60 requests a minute (`ABOUT_ME_THROTTLE_RATE`); above it the answer is `429`. A shared demo account can be changed here; the next `load_demo` restores its invented data.

## `GET /api/services/`

Authenticated (JWT, or the browser session cookie). Read-only status of the optional services (`backend/core/services_status.py`, see `docs/services.md`): `email` is `file`, `console`, `smtp` or `other`; `ai` and `ocr` are `not_configured`. It never returns hosts, keys or paths. Without valid credentials: `401` or `403`.

## `GET /api/demo/personas`

Open to anyone, but only when `BIOHACKIT_DEMO_MODE` is on; otherwise `404`. Returns the demo users (`is_demo`) as a list of `display_name`, `username` (the demo sign-in identifier) and `password` (the `BIOHACKIT_DEMO_PASSWORD` setting). There is no `email` field. In demo mode `POST /api/auth/register/` answers `403`, and the allauth account, social and headless sign-up paths are refused. Every write under `/_allauth/<client>/v1/account/` (password, e-mail, phone, linked providers, authenticators) and on the matching HTML pages under `/accounts/` also answers `403` (`backend/accounts/middleware.py`), so the listed password keeps working. The same holds for a request to link a third-party login (`process=connect`) on `/_allauth/<client>/v1/auth/provider/redirect`, `/_allauth/<client>/v1/auth/provider/token` and `/accounts/<provider>/login/`; the return from the provider links nothing either, also when its e-mail address is that of a demo user (`backend/accounts/adapters.py`).

## `POST /api/demo/login`

Open to anyone, but only when `BIOHACKIT_DEMO_MODE` is on; otherwise `404`. Send `username` (ignoring case) and `password` of a demo user; the answer is `200` with `is_authenticated: true` and starts the browser session (session and `csrftoken` cookies). A wrong name or password, or a non-demo user, answers `400`. The `/demo` page signs in with it.

## `GET /api/profiles/<display_name>/`

Open to anyone, no credentials read. Returns the profile with the same fields as `profile` above. During the trial of the first release (setting `BIOHACKIT_TRIAL`, on unless it is set to `false`) every profile is `404`, also for its owner, who reads it at `GET /api/auth/me/`. After the trial the profile is returned only when the person accepted that their data are public (no route stores this yet) and both the profile and its account are public; otherwise `404`. A profile that is not shown and an unknown name look the same. The rule is in `backend/accounts/visibility.py`.

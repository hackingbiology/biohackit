# Staging

Public test instance of biohack.it at <http://51.158.36.151:18800>.

**Policy:** demo data only, `X-Robots-Tag: noindex` on every response, no
password wall. Never put real health data here: every visitor can enter as the
same three invented people and read what others wrote there.

## Enter as an invented person

1. Open <http://51.158.36.151:18800/demo>.
2. Choose one of the three people. The form fills itself.
3. Sign in, then open the lab reports.

The people and their lab results are invented (`docs/DEMO-DATA.md`). Their
password is public on purpose: `/api/demo/personas` shows it to everybody
(Q3297). Sign-up is closed, because staging runs with `BIOHACKIT_DEMO_MODE=true`.

Every start of the container runs `load_demo`, which puts back the lab reports,
protocols, products, intakes, password and username of the three people. It also
prepares the therapy sessions to mark for that day and the next 14 days; after that the
container must start again to have new ones (Q2875). The intakes to mark need no start:
the site works them out from the protocols on every day. Until the next start, a
change made by one visitor is what everybody sees: for example, a deleted lab
report stays missing. A visitor cannot erase one of the three people, or change
their username, password, e-mail or sign-in methods: in demo mode the server refuses
it with `403`, so the password shown on `/demo` keeps working for everybody (Q3299).
A person who is missing for another reason, for
example because an operator deleted the account, stays missing for everybody until
the next start creates it again. Other things a visitor added, such as a nutrition
plan or an exercise session, stay.

## Run

Staging is one container with one volume (x04 e2). From a clone of the repository:

```bash
export SECRET_KEY='<long random string>'        # required, no default
export DEMO_USERNAME='demo@example.com'         # optional; one more, empty demo account
export BIOHACKIT_DEMO_PASSWORD='<password>'     # optional; shown to every visitor on /demo
docker compose -p biohackit-staging -f docker-compose.staging.yml up -d --build
```

`SECRET_KEY` is the only value you must give; a `.env` file next to the compose
file that holds only `SECRET_KEY` is enough. Every other variable has a default.

`load_demo` creates the three invented people. `seed_demo` adds one more demo
account, without data, only when `DEMO_USERNAME` is set. If that account exists
already, `seed_demo` keeps its old password, so it may differ from the one that
`/demo` shows.

### Before the first deploy with demo mode

Demo mode refuses to start when the database holds a user who is not a demo user.
Sign-up was open on staging until now, so there may be some. The deploy timer runs
by itself, so count them before the change is merged, while the old container runs:

```bash
docker compose -p biohackit-staging -f docker-compose.staging.yml exec -e BIOHACKIT_DEMO_MODE=false frontend \
  python manage.py shell -c "from accounts.models import User; print(User.objects.filter(is_demo=False).count())"
```

`0` means that the change can be merged. With any other number the container would not
start: a person decides what to do with those users (Q3298). Nothing in the
repository deletes users or the volume.

## Signing in with an e-mail

The people of `/demo` do not need this. It is for the account of `DEMO_USERNAME`.
The sign-in form is passwordless: it asks for an e-mail and sends a code. On
staging the e-mail backend is the console, so the code is printed in the
container log. Read it with:

```bash
docker compose -p biohackit-staging -f docker-compose.staging.yml logs frontend
```

and enter it for the demo e-mail. The page `/demo` is the only page that accepts
`BIOHACKIT_DEMO_PASSWORD`: the pages that Django renders itself are not routed on
staging (see "What is reachable" below). Whether the sign-in API under `/_allauth`
accepts a password on staging was not checked (Q1552).

## What runs

- One service, built by the `Dockerfile` at the repository root (build context:
  the repository root, limited by `.dockerignore` to `backend/`, `frontend/`,
  `data/demo/personas.json` and `tools/demo/check_dataset.py`):
  1. a Node stage builds the user interface as static files
     (`BIOHACKIT_STATIC_EXPORT=1`, and `NEXT_PUBLIC_API_URL` empty so the
     browser calls the API on the same address as the pages);
  2. a Python stage installs the backend (`uv sync --frozen --no-dev`), copies
     those files and collects the admin styles.
- On start the container runs `manage.py migrate`, `manage.py seed_demo`,
  `manage.py link_substances --offline`, `manage.py seed_reference`,
  `manage.py load_demo --personas ../data/demo/personas.json`, then
  `python -m biohackit.cli serve --host 0.0.0.0 --port 8000 --no-browser`: one
  process serves the pages, `/api` and `/_allauth` on the same address and runs
  the background jobs. `DEBUG=false`, `NOINDEX=true`,
  `BIOHACKIT_HIDE_SERVER_PAGES=true`, `BIOHACKIT_DEMO_MODE=true`.
- `BIOHACKIT_TRIAL` is not set, so the trial is on: visitors see no profile and no
  protocol, those of the demo personas included. Setting it to `false` publishes nothing
  by itself (`backend/accounts/visibility.py`, Q3679).
- If `migrate` or `seed_demo` fails, the container stops. If `link_substances`,
  `seed_reference` or `load_demo` fails, its error is in the container log and the site
  starts with the data it had.
- The database is the SQLite file `/data/biohackit.sqlite3`; uploads go to
  `/data/private_media`. `/data` is the one named volume, `data-staging`. A backup
  is a copy of that folder taken while the container is stopped.
- There is no database server and no Node.js server. No `DATABASE_URL` is set.
- Only `18800:8000` is published on the host.
- The service is still called `frontend`. The deploy command has no
  `--remove-orphans`, so only a service with that name replaces the old container
  that held port 18800 (Q1546).

## What is reachable

Port 18800 is the Django process itself. In the old stack it was the Next.js
server, which passed on only `/api/` and `/_allauth/`; `/admin/` and
`/accounts/` could not be reached from outside. To keep it that way the compose
file sets `BIOHACKIT_HIDE_SERVER_PAGES=true` (off by default everywhere else):

| Path | On staging |
|---|---|
| pages of the user interface | served |
| `/api/`, `/_allauth/` | served |
| `/admin/` (the Django admin, with its password form) | 404, not routed |
| `/accounts/login/`, `/accounts/signup/`, `/accounts/password/reset/` and the other HTML account pages | 404, not routed (`HEADLESS_ONLY` is on) |
| `/accounts/<provider>/login/` and `/callback/` (third-party sign-in) | routed; no provider is configured on staging |
| `/static/` (admin styles) | served, as files only |

`backend/tests/test_staging_container.py` checks this table for `/admin/` and
the account pages, and `tools/staging/smoke.py` requests them and expects 404.
To use the admin on an instance, leave the variable unset. The decision and what
was not checked are in Q1552.

## Moving from the three-container stack

Nothing is deleted by the deploy and no data is moved: staging held demo data
only (Q1545). After the first deploy of this file the old `backend` and `db`
containers may still run, without a published port, and the old volumes
`pgdata-staging` and `private-media-staging` still exist. Removing them is a
manual step for the operator, proposed in Q1545; no script does it.

## Check without Docker

```bash
backend/.venv/bin/python tools/staging/smoke.py
```

runs the same steps on your machine without a container: it copies `frontend/`
to a temporary folder, installs it from the frozen lockfile, builds the static
files, then runs `migrate`, `seed_demo`, `link_substances --offline`, `seed_reference`, `load_demo` and
`biohackit serve` on an empty temporary data folder and requests `/`, `/demo` and `/api/public/protocols/`
(200) and `/admin/` and `/accounts/login/` (404). Then it enters as each of the
three people and expects at least one lab report. A failed
`link_substances`, `seed_reference` or `load_demo` stops the smoke, unlike the container. It never uses the database named in your
`backend/.env`: it sets `DATABASE_URL` to empty, with every setting of the
compose file, and stops before `serve` when `biohackit.sqlite3` is not in the
temporary folder after `migrate`. It also
fails when a built file contains `http://localhost:8000`: the image builds the
pages with an empty `NEXT_PUBLIC_API_URL`, so the browser calls the API on the
address that served the page, and that string appears only when the setting is
missing. It does not
build the image; the image build and the container start are checked only by a
real deploy (Q1547).

## Troubleshooting: `ERR_PNPM_IGNORED_BUILDS`

pnpm 10 and later fail `pnpm install` when a dependency has a build script
that is neither allowed nor ignored. The frontend therefore pins pnpm with
`packageManager` in `frontend/package.json` (read by `corepack enable` in
the root `Dockerfile`) and declares the policy next to it:

- `pnpm.onlyBuiltDependencies`: `sharp` (native image optimisation for
  `next build`).
- `pnpm.ignoredBuiltDependencies`: `unrs-resolver` (only used by lint tooling).

To approve a new dependency's build script, add its name to
`onlyBuiltDependencies`; to refuse it, add it to `ignoredBuiltDependencies`.
Keep `BUILD_SCRIPT_PACKAGES` in `frontend/src/__tests__/pnpm-build-policy.test.ts`
in step. If you bump the pinned pnpm, move the policy to the place that
version reads (`pnpm-workspace.yaml` in newer pnpm) and copy that file in the
`frontend` stage of the root `Dockerfile`, before `pnpm install`.

## Throttle client address

`DRF_NUM_PROXIES` (default `0`) is the number of reverse proxies in front of Django. At `0` the
throttles use the connection address and ignore `X-Forwarded-For`, so a spoofed header cannot dodge
the anonymous throttle on `/api/public/protocols/`. The staging compose leaves it at `0`: no
proxy runs in front of the one process any more (the Next.js hop of Q139 is gone). Whether Django
sees each visitor's own address through Docker's port publishing has not been checked (Q1547).

## Reference rows

Each start runs `seed_reference`, after the linking and before `load_demo`. It loads the reviewed
files of `backend/terminology/seed/` (today: the first analytes, with code and unit) and prints in
the container log what the first release still lacks, each analyte with the reason. An analyte that
`load_demo` had created takes its reviewed name and source and keeps its results. A second run
changes nothing. The LOINC release is not on staging: the codes were checked before the commit
(`docs/research/mvp1-reference-data.md`).

## Evidence catalog

The catalog (`/catalog`) is filled by one command, run by hand; it writes nothing when
the source did not change:

    docker exec biohackit-staging-frontend-1 python manage.py import_evipedia

It downloads about 62 MB from evipedia.ai and stores about 93 MB in the data volume.

Each start of the container runs `link_substances --offline`. It gives each substance of the
catalog its row and its names, and asks nothing to any service. With an empty catalog it writes
nothing. Then `load_demo` links what the demo people take to the catalog, and prints how many
links are missing. So after the first import, start the container again, or run by hand:

    docker exec biohackit-staging-frontend-1 python manage.py link_substances --offline
    docker exec biohackit-staging-frontend-1 python manage.py load_demo --personas ../data/demo/personas.json

The start never downloads the catalog. `--offline` cannot be used with `--dir` or `--limit`.

After an import, the same command without `--offline` also looks up the names on PubChem:

    docker exec biohackit-staging-frontend-1 python manage.py link_substances

It asks at most 2 names per second (PubChem allows 5), so the first run over some thousands of
names can take an hour or more. NCBI asks to run series of more than 100 requests at weekends or
between 9 pm and 5 am US Eastern time on weekdays
(https://www.ncbi.nlm.nih.gov/home/about/policies/, read on 2026-12-29). Every answer is stored:
stop it at any time and run it again to go on. A name that PubChem refuses is listed under
"no answer" and is asked again at the end of the next run. `--limit 90` asks only that many names. `--dir PATH`
works without the network, from a file `answers.jsonl` with one line for each name:
`{"name": "...", "cids": [1], "fetched_on": "2026-12-29"}` (an empty list means "not found").
What did not agree is listed for staff on the page `/substances/review`.

The same command then asks Wikidata for each PubChem code found: UNII, ATC and the names in Italian
and Chinese. It sends one query at a time, with a pause of 1 second, and only the code, never a
name. These answers are stored too, and `--limit` counts them apart. If Wikidata asks for a pause
of more than 2 minutes the command ends: run it again later. "compounds without one clear item or
UNII" lists the codes for which nothing, or no UNII, was written, because Wikidata gives more than
one. With `--dir`, the optional file `wikidata.jsonl` holds one line for each code:
`{"cid": 1, "items": [{"item": "Q...", "cids": [1], "unii": ["..."], "atc": ["..."], "names": [{"language": "it", "name": "..."}]}], "fetched_on": "2026-12-29"}`
(an empty list of items means "no item").

Both commands also link the lab markers of the reviews to the biomarkers of the site, and print
"marker rows linked to a biomarker" and "as written". A marker is linked only when it is, whole, a
name that a person reviewed for exactly one biomarker. The table of these names starts empty. Staff
add them in the Django admin (`/admin/`, "Biomarker synonyms"): saving a name there is its review,
and the next `link_substances` applies it. Staging does not serve the admin (see "What is
reachable"), so there every marker stays as written (Q2746).

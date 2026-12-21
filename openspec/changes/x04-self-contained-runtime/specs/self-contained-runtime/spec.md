## ADDED Requirements

### Requirement: The whole application runs as one process
The system SHALL start its API, user interface and background jobs with a single command (`biohackit serve`) in one operating-system process, with no database server, Node.js server, message broker or other service to install or start, and SHALL apply pending database migrations on start. The command SHALL listen on this computer only (127.0.0.1, port 8000) unless `--host` or `--port` is given, SHALL use the data directory given by `--data-dir` when present, and, when no secret key is configured, SHALL create one once and keep it in the data directory, readable by the owner only. Unless `PRIVATE_MEDIA_ROOT` is configured, the command SHALL keep uploaded files in the `private_media` folder of the data directory.

#### Scenario: Fresh desktop start
- **WHEN** a user installs the package on a machine with only Python and runs `biohackit serve` with an empty data directory
- **THEN** one process creates the database file, applies all migrations, serves the user interface and the API on one local URL, and the sign-in page loads

#### Scenario: First start creates the secret key
- **WHEN** `biohackit serve` starts with no `SECRET_KEY` configured
- **THEN** a random key is written once to the data directory, readable by the owner only, the same key is used on every later start, and a configured `SECRET_KEY` is never replaced

#### Scenario: No second service is needed
- **WHEN** the application runs with its default settings
- **THEN** no TCP connection is opened to a database server, a Node.js server or a broker, and the full test suite passes against the default database

### Requirement: Background jobs run inside the process from a jobs table
The system SHALL keep background work as rows of a jobs table in the same database as all other data, and `biohackit serve` SHALL run the queued jobs in a worker thread of its own process, with no message broker, no queue library and no other service. A job SHALL be claimed by one worker only. A job whose handler fails SHALL be tried again after a delay, up to a fixed number of attempts, and SHALL then be marked failed with the text of the last error; a failing job SHALL NOT stop the worker, and a handler that asks the process to exit SHALL count as a failed attempt and SHALL NOT end the worker or the process. A job left running when the process stopped SHALL be queued again on the next start while it has attempts left. `biohackit serve` SHALL do this only once it listens on its address, so that a start refused because the port is taken changes no job. A job whose handler is cut short by an interrupt of the worker (Ctrl+C) SHALL leave the running state before the worker exits, and an outcome that could not be written because of a database error SHALL be written by a later step of the same worker. Because a stop can interrupt a job at any point, a job handler SHALL be safe to run more than once. `biohackit serve --no-jobs` SHALL start no worker, and `manage.py run_jobs` SHALL run the same jobs from a separate command for hosted instances.

#### Scenario: Queued job runs in the serve process
- **WHEN** a job of a registered kind is queued while `biohackit serve` runs
- **THEN** the worker thread of that process runs its handler with the stored payload, the job is marked done with its start and end time, and no connection to a broker is opened

#### Scenario: Failed job is retried then marked failed
- **WHEN** the handler of a job raises an error on every attempt
- **THEN** the job is queued again with a delay after each failed attempt until its maximum number of attempts is reached, it is then marked failed with the text of the last error, and the worker goes on to run the next job

#### Scenario: Job interrupted by a stop runs again after restart
- **WHEN** the process stops while a job is running and `biohackit serve` is started again
- **THEN** the job is queued again at start and its handler runs again; a job that had already used all its attempts is marked failed instead

#### Scenario: A job is claimed by one worker only
- **WHEN** two workers try to take the same queued job at the same time
- **THEN** exactly one of them runs its handler and the other finds no job to run

### Requirement: One container, one volume
The project SHALL provide one container image, built by the `Dockerfile` at the repository root, that contains the static user interface and runs `biohackit serve` on the embedded database, with the data directory (database file and uploaded files) on one volume. The staging compose file SHALL define exactly one service and one named volume, SHALL publish only port 18800, SHALL set no `DATABASE_URL` and SHALL need no value from the operator other than `SECRET_KEY`. Because the published port is the application process itself, the staging compose file SHALL switch off the pages that the server renders itself (`BIOHACKIT_HIDE_SERVER_PAGES`): the admin site and the HTML account pages SHALL NOT be routed there, while the user interface, `/api` and the sign-in API `/_allauth` stay. The setting SHALL be off by default.

#### Scenario: Staging compose has one service and one volume
- **WHEN** `docker-compose.staging.yml` is read
- **THEN** it defines exactly one service built from the root `Dockerfile` and one named volume mounted on the data directory, publishes only host port 18800 mapped to the port of `biohackit serve`, and names no database server and no `DATABASE_URL`

#### Scenario: Container start needs only SECRET_KEY
- **WHEN** the staging compose file is started from a clean clone with a `.env` that holds only `SECRET_KEY`
- **THEN** every other variable has a default, every file the image build copies is in the repository and not excluded from the build context, the build exports the static user interface (`BIOHACKIT_STATIC_EXPORT=1`), and the container applies migrations, runs the demo seed and then runs `biohackit serve` on every address of the container without opening a browser

#### Scenario: Staging does not route the server-rendered pages
- **WHEN** the application runs with `BIOHACKIT_HIDE_SERVER_PAGES` on, as the staging compose file sets it
- **THEN** `/admin/` and the HTML account pages under `/accounts/` (sign-in, sign-up, password reset) answer 404 to GET and POST, the user interface, `/api` and `/_allauth` still answer, the callbacks of third-party sign-in under `/accounts/` stay routed, and with the setting off (the default) the admin site and the account pages are routed as before

### Requirement: Data lives in one data directory
The system SHALL keep all its persistent state — the database file, uploaded files and imported reference releases — under one data directory, configurable by one setting, with a per-user default for each operating system.

#### Scenario: Database defaults to the data directory
- **WHEN** `DATABASE_URL` is unset and `manage.py migrate` runs
- **THEN** the SQLite file `biohackit.sqlite3` is created in the data directory in WAL mode with every migration applied, and a set `DATABASE_URL` still selects that database

#### Scenario: Backup is a copy of the directory
- **WHEN** the process is stopped, the data directory is copied to another machine and `biohackit serve` is started there with that directory
- **THEN** the same users, measurements, uploads and terminology are present

### Requirement: Database-portable code
The code SHALL use only database features available through the Django ORM on SQLite; any database-specific code (full-text search) SHALL live behind one adapter module, and no TimescaleDB feature SHALL be used.

#### Scenario: Portability gate
- **WHEN** a change imports `django.contrib.postgres` or uses `RunSQL` outside the search adapter, or adds a TimescaleDB dependency
- **THEN** the gate fails and names the file

#### Scenario: Measurements without a hypertable
- **WHEN** measurements of one subject are listed for a time window on the default database
- **THEN** the result equals the previous hypertable behaviour (same rows, same order) and uses the (subject, time) index

### Requirement: Terminology search works on the embedded database
The LOINC and substance search SHALL return ranked matches for whole words and for partial names (at least three characters) on the default database, with the same throttling and length limits as before.

#### Scenario: Partial name match
- **WHEN** a user searches "chol" with the LOINC 2.83 core table imported
- **THEN** terms whose names contain "cholesterol" are returned, ranked, within the existing limits

### Requirement: LOINC import is fast on the embedded database
The LOINC import SHALL write each table in fixed-size batches inside its one transaction, so that the number of database queries grows with the number of batches and not with the number of rows, and the search index SHALL be rebuilt once after the import.

#### Scenario: Import queries do not grow per row
- **WHEN** a release with twice the rows is imported into an empty database
- **THEN** the number of queries grows by at most the number of extra batches per table, not by the number of extra rows

#### Scenario: Batched re-import keeps the same result
- **WHEN** the same release is imported a second time
- **THEN** nothing is created, every row is counted as updated, the stored rows and the search result are unchanged, and the search index is rebuilt once

### Requirement: The interface is served without a JavaScript server
The frontend SHALL be built as static files that the same process serves on the same origin as the API; pages that need server data SHALL fetch it in the browser; no route SHALL depend on a Node.js runtime.

#### Scenario: Every route works from the static build
- **WHEN** the static build is served by `biohackit serve` and each frontend route is opened, including every dynamic route (`/labs/reports/<id>`, `/protocols/<id>`, `/protocols/<id>/diff`)
- **THEN** each page renders, signed-out access to a protected page leads to sign-in, and no request goes to a Node.js process

#### Scenario: Client routes fall back to the exported page
- **WHEN** the export folder is set and `/today`, `/labs/reports/42`, `/protocols/7`, `/protocols/7/diff?from=1&to=2` and an unknown path are requested
- **THEN** `/today` returns `today.html`, `/labs/reports/42`, `/protocols/7` and `/protocols/7/diff` return their pre-rendered shell (a `.txt` payload request returns the shell `.txt`), an exported file of the same path wins over the shell, a test fails when a `[param]` page under `frontend/src/app` has no shell fallback, the unknown path returns `404.html` with status 404, `_next/static/` files are cacheable as immutable, and a path leaving the folder returns 404

#### Scenario: Backend paths are never shadowed
- **WHEN** `/api/`, `/_allauth/`, `/admin/`, `/accounts/` or `/static/` paths are requested while the export folder is set
- **THEN** Django's own views answer them, never the exported pages, and with the setting unset no catch-all route exists

### Requirement: Exact decimals
The system SHALL never store a decimal rounded: on a database that cannot hold a decimal digit for digit (SQLite keeps 15 significant digits), every write path of a wide DecimalField (product ingredient amount, lab reported and normalised value, therapy parameter, intake amount, unit conversion factor, reference range bounds) SHALL refuse the value with a field error or leave the derived value empty, and PostgreSQL SHALL keep the full column width.

#### Scenario: Decimals are never stored rounded
- **WHEN** a value with more than 15 significant digits is written to such a field on the default SQLite database
- **THEN** a field error names the field and nothing is stored, and a derived value that would not be exact stays empty instead of being stored rounded

### Requirement: No external service is required to run
E-mail, AI narration, OCR and any third-party API SHALL be optional; with none configured, every core feature (accounts, data entry, import, export, search) SHALL work, and each optional feature SHALL say plainly in the interface that it is not configured.

#### Scenario: Offline desktop
- **WHEN** the application runs on a machine without network access and without e-mail or AI settings
- **THEN** sign-up confirmation is written to the local mail file, data entry and export work, and AI-only features show "not configured" instead of an error

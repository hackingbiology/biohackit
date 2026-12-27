# Cross-cutting review — Demo coherence (2026-12-27)

Status: SKELETON — review in progress; sections below are filled as evidence is read.

Scope: `data/demo/personas.json`, `backend/demo`, `load_demo`, demo login, and what a
visitor of the demo sees on every page under `frontend/src/app`. Yardstick: the
definition of done in `docs/ROADMAP.md:50-53` ("every feature, shown in the demo data").

Method: static reading only (no test, build, server, network or git command was run).

## Headline (preliminary)

- `data/demo/personas.json` is not present in the working tree (the directory
  `data/demo/` does not exist); `docs/DEMO-DATA.md:8-15` records that no dataset is
  committed. Everything below that depends on the file is therefore "empty" or "error"
  for a visitor until a dataset exists.

## Page-by-page: what a demo visitor sees

(to be filled)

## Features with no demo data

(to be filled)

## Cross-references that would break

(to be filled)

## Findings

(to be filled)

## Not checked

(to be filled)

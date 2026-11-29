# Software landscape dataset

This folder holds the biohack.it software landscape: products, open-source apps, libraries, databases, standards, research initiatives and AI models, each described with evidence. It belongs to the OpenSpec change `openspec/changes/x02-landscape-taxonomy`.

Status on 2026-11-29: the taxonomy (version 1.0.0), the entry schema and the validator exist. There are no entries yet.

## Layout

```
data/landscape/
  README.md                  this file
  taxonomy.json              the feature taxonomy (domain → capability → feature)
  schema/entry.schema.json   JSON Schema (draft 2020-12) for one entry
  entries/<segment>/<id>.json   one file per entry (written by the segment tasks)
```

The validator is `tools/landscape/validate.py` (see "The validator" below). The method document (`docs/research/landscape-method.md`, task a1) is a separate task and is not part of this folder.

## The taxonomy

`taxonomy.json` has four parts.

- `metadata`: version, date, source files and the rules below.
- `nodes`: 9 domains, 32 capabilities and 99 features. Each node has `id`, `level`, `label`, `definition`, `inclusion_criteria`, `parent`, `maps_to` and `derived_from`. Some nodes have a `note`.
- `legacy_columns`: where each column of the old feature matrix went.
- `legacy_segments`: the 19 old segments, their folder name and the nodes that came from them.

Rules:

- A node id is lower-case and unique. It is never renamed or reused. A change of meaning gets a new id and a new taxonomy version.
- `parent` is `null` only for a domain. A capability's parent is a domain. A feature's parent is a capability.
- `maps_to` lists biohack.it requirement titles, copied exactly from a `### Requirement:` line in `openspec/specs/*/spec.md`. Only features carry a mapping. An empty list means no biohack.it requirement covers the feature.
- Each of the 158 requirement titles in `openspec/specs` on 2026-11-28 appears in exactly one feature.
- The taxonomy contains no product, no licence fact and no cell value.

The taxonomy has only two sources: the 26 capability folders in `openspec/specs/`, and the feature matrix and category map of `docs/analysis/competitive-landscape.html`. The 26 spec capabilities keep their folder name as node id. Six more capabilities come from the old matrix columns and segments (`openness`, `microbiome`, `device-and-sensor-data`, `health-record-aggregation`, `data-infrastructure`, `research-tooling`).

Nodes that come only from a segment name have a short working definition, because the old page gives a name and a product list and nothing more. A segment task that needs a sharper definition proposes it as a taxonomy change; it does not stretch the node.

### Old matrix columns

The old matrix has nine columns. Eight map to one feature node each.

| Old column | Node |
|---|---|
| Open source | `open-source` |
| Open data | `open-data` |
| Standards-coded | `standards-coding` |
| Intervention→biomarker | `intervention-biomarker-link` |
| N-of-1 | `n-of-1-study` |
| Causal inference | `causal-inference` |
| Biological clocks | `biological-clocks` |
| Self-hosting | `self-hosting` |

The ninth column, "Target", holds an audience name and not a yes/no value. It maps to the `target_user` facet of the entry schema and to no node (docs/QUESTIONS.md Q173).

## Segment folders

The list is fixed. It is the `segment` list in `schema/entry.schema.json`. An entry's `segment` value is the name of the folder that holds its file.

The 19 old segments use the category names already used in `analysis/README.md`:

| Folder | Old segment name |
|---|---|
| `biohacker-os` | Emerging Biohacker OS |
| `participatory-research` | Participatory / n-of-1 research |
| `phr-aggregator` | PHR / health-data aggregators |
| `lab-first-commercial` | Lab-first commercial platforms |
| `consumer-tracker` | Consumer protocol/stack trackers |
| `peptide-tracker` | Peptide trackers |
| `quantified-self` | Quantified-self & wearables analytics |
| `bioage-leaderboard` | Biological-age leaderboards |
| `cgm` | CGM ecosystems |
| `sleep` | Sleep / recovery |
| `nutrition` | Nutrition |
| `genomics` | Genomics / DNA |
| `microbiome` | Microbiome |
| `neurofeedback` | Neurofeedback / brain |
| `aging-clock-library` | Aging-clock libraries |
| `bioinformatics` | Bioinformatics toolkits |
| `wetlab-eln` | Wetlab / DIYbio ELN |
| `wearable-infra` | Wearable data infrastructure |
| `medical-infra` | Medical data infrastructure |

Five more folders:

| Folder | Used by | Content |
|---|---|---|
| `new` | task b20 | entries that were not on the old map |
| `register-libraries` | task c1 | libraries and frameworks from `docs/ecosystem/` |
| `register-reference-data` | task c2 | databases, terminologies and reference datasets |
| `register-standards` | task c3 | standards |
| `register-ai-and-initiatives` | task c4 | AI models and research initiatives |

The names of these five folders are a default (docs/QUESTIONS.md Q175).

## An entry

An entry has `id`, `name`, `kind`, `segment`, `taxonomy_version`, `facets` and `features`. `aka` and `homepage` are optional.

`kind` is one of `product`, `open-source-app`, `library`, `database`, `standard`, `research-initiative`, `ai-model`.

### Evidence

Every value other than `unknown` carries three things:

- `url`: the page that was read (http or https);
- `fetched`: the date it was read, as `YYYY-MM-DD`;
- `quote`: a short quotation copied word for word from that page.

If no evidence was read, the value is `unknown`. A value is never inferred from tone, from another product or from memory.

### Feature cells

`features` is an object. Each key is the id of a **feature** node in `taxonomy.json`. A feature that is not listed counts as `unknown`.

| Value | Meaning | Needs |
|---|---|---|
| `yes` | the source shows the feature, as the node's inclusion criteria describe | `url`, `fetched`, `quote` |
| `partial` | the source shows part of it; several nodes say what counts as partial | `url`, `fetched`, `quote` |
| `no` | the source states that the feature is absent | `url`, `fetched`, `quote` |
| `unknown` | no evidence was read | nothing |
| `unverified-legacy` | a cell copied from the old matrix and not yet re-verified | `url`, `fetched`, `quote`, and `legacy_value` (`yes` or `no`) |

For `unverified-legacy`, the URL, date and quotation come from the source the old cell was built on (the captures in `analysis/sources/`, dated 2026-08-20). If no quotation can be found there, the cell is `unknown` (docs/QUESTIONS.md Q175). An old "?" cell is plain `unknown`.

### Facets

All facets are required. A facet that was not researched has the value `unknown`.

| Facet | Value |
|---|---|
| `licence` | SPDX identifier or expression where one exists, otherwise the licence name as the source states it |
| `code_openness`, `data_openness`, `export`, `api` | `yes`, `partial`, `no` or `unknown` |
| `hosting_model` | a list; each item is `saas`, `self-hosted` or `local-first`, or one item `unknown` |
| `data_types`, `standards_supported` | a list of free-text items, each with its own evidence, or one item `unknown` |
| `pricing_model`, `target_user`, `privacy_posture`, `ai_use` | free text in the words of the source, or `unknown` |
| `maintenance` | `last_release`, `commit_activity` and `maintainers`, each with its own evidence and fetch date |
| `reuse_decision` | `adopt`, `integrate`, `learn-from`, `watch`, `avoid` or `unknown`, with `scan` (a file in `docs/ecosystem/`) and `decided` (date) |

The reuse decision is biohack.it's own decision, not a fact about the entry. Its evidence is the module scan that records it, so it has no URL and no quotation (docs/QUESTIONS.md Q175). An entry task copies a decision from a scan; it does not take one.

Individual people are not named in an entry, except as the listed authors of a cited publication or repository.

## How a segment task adds entries

1. Take the product list of your segment from `openspec/changes/x02-landscape-taxonomy/tasks.md`. Write only under `data/landscape/entries/<your segment>/`.
2. For each product choose an id: lower-case letters, digits and hyphens. Check that no other folder already has `<id>.json`.
3. Fetch the product's own pages on the day (site, documentation, repository, licence file). For each facet and each feature you can decide from what you read, write the value with `url`, `fetched` and `quote`.
4. Leave everything else `unknown`. Do not copy a value from the old matrix as `yes` or `no`; an old cell goes in only as `unverified-legacy`.
5. Use only feature ids that exist in `taxonomy.json`, and set `taxonomy_version` to its version. If a feature you observe has no node, do not invent an id: record it as a question in `docs/QUESTIONS.md` so the taxonomy can get a new version.
6. Run `python3 tools/landscape/validate.py` and fix every finding before you commit. The gates run the same command.

## The validator

`python3 tools/landscape/validate.py` checks the whole dataset. It uses only the Python standard library. It reads `schema/entry.schema.json` at run time, so the schema stays the single source of the rules.

| Exit code | Meaning |
|---|---|
| 0 | the dataset is valid; a dataset with no entries is valid |
| 1 | there are findings; each one is printed on its own line |
| 2 | the validator could not run: the schema or the taxonomy is missing or broken, or the schema uses something the validator does not cover |

A finding names the file, the entry id and the place, for example:

```
landscape: consumer-tracker/<id>.json: entry '<id>': feature 'open-source': missing 'url'
```

What it checks:

- Every rule of the entry schema. This includes the evidence rule: a value other than `unknown` needs `url`, `fetched` and `quote`.
- `fetched` and `decided` are real calendar dates. A URL has a host.
- Every key of `features` is the id of a **feature** node in `taxonomy.json`. The id of a domain or a capability is refused.
- An entry id is used once in the whole dataset. The file is named `<id>.json`.
- The folder is one of the fixed segment folders, and the entry's `segment` is the name of its folder.
- In `hosting_model`, `data_types` and `standards_supported`, `unknown` is the only item of its list.
- A quotation is not blank: a `quote` made only of spaces is refused. The same holds for the `value` of a facet.
- A JSON object does not repeat a key.
- `entries/` holds only segment folders, and a segment folder holds only `.json` files.

What it does not check (docs/QUESTIONS.md Q176–Q178):

- It does not fetch a URL and does not compare a quotation with the page.
- It does not compare `taxonomy_version` with the version of `taxonomy.json`.
- It does not check that the `scan` file of a reuse decision exists.
- It does not check the taxonomy itself.

The validator covers only the schema keywords listed under "Checks run" below. If a later schema version uses another keyword, type or format, the validator stops with exit code 2 until it is extended. Tests: `backend/tests/test_landscape_validate.py`; they use a made-up product in a temporary folder.

To check another copy of the dataset: `python3 tools/landscape/validate.py --dataset <folder>`.

## Checks run for version 1.0.0 (2026-11-28)

| Command | Result |
|---|---|
| `python3 -m json.tool data/landscape/taxonomy.json /dev/null` | exit 0 |
| `python3 -m json.tool data/landscape/schema/entry.schema.json /dev/null` | exit 0 |
| for every `maps_to` title: `grep -rFxq --include=spec.md -- "### Requirement: <title>" openspec/specs` | 158 titles, 158 distinct, 0 not found |
| scratch script over `taxonomy.json` (ids unique and lower-case, parent level, `maps_to` only on features, every capability has a feature) | 140 nodes, 0 errors; 158 of 158 requirement titles mapped, none twice; 14 features with an empty `maps_to` |
| `Draft202012Validator.check_schema` (jsonschema 4.10.3 of the system Python, used for this check only) plus 27 synthetic entries | schema valid; 27 of 27 accepted or refused as intended |

The scratch scripts are not in the repository: no code is part of this task. The committed validator is task a3. The schema uses only these keywords, so a standard-library validator can cover it: `type`, `enum`, `const`, `required`, `properties`, `additionalProperties`, `propertyNames`, `items`, `minItems`, `uniqueItems`, `minLength`, `pattern`, `format`, `$ref`, `$defs`, `allOf`, `not`, `if`/`then`/`else`.

## Licence

The proposal's default is CC BY 4.0 for this dataset (docs/QUESTIONS.md Q165, not yet confirmed). The licence file comes with task d4.

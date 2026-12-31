# Open source health software with an MCP server

A living list, kept for biohack.it: what exists, what we can reuse, whom we may write to. Ticket [#716](https://github.com/hackingbiology/biohackit/issues/716).

**Scope.** Open source software about personal health, or health reference data, that an AI assistant can use through the Model Context Protocol. Commercial services are in the last table, only because they teach us something.

**How it was made.** GitHub search on 2026-12-31 (topics `mcp`, `mcp-server` with `health`, `healthcare`, `fitness`, `nutrition`, `fhir`, `apple-health`, `wearables`, and free text), then the README of each project. Stars, licence and last change come from the GitHub API on that day. **Nothing here was installed or tried.** A listing is not a recommendation. Projects without a licence are left out: without one, the code cannot be reused.

**To update it:** run the search again, check the README and the licence file, change the date. Add a project only if its README describes the MCP server.

## Personal health records
| Project | Licence | Stars | Last change | What it does | For us |
|---|---|---|---|---|---|
| [thetahealth/mirobody](https://github.com/thetahealth/mirobody) | Apache-2.0 | 2032 | 2026-12-30 | Self-hosted record built from lab reports and devices; offline terminology engine; MCP | **study first**: matching of lab names to standard terms |
| [DrBradStanfield/roadmap](https://github.com/DrBradStanfield/roadmap) | MIT | 13 | 2026-12-31 | Record in the person's own cloud, preventive plan with citations, hosted MCP, nine tools for the record | **closest to our MVP**: file reading in the chat, two-step confirmation, review history with OpenAI |
| [EnriqueNeyra/syntropy-health](https://github.com/EnriqueNeyra/syntropy-health) | AGPL-3.0 | 22 | 2026-12-31 | Self-hosted record from patient portals and wearables | same licence as ours |
| [GeiserX/OwnHealth](https://github.com/GeiserX/OwnHealth) | AGPL-3.0 | 14 | 2026-12-31 | Labs, records, wearables, genome; no AI inside; source behind every value; MCP | review of uncertain results; screenings by country |
| [zilet/cairn](https://github.com/zilet/cairn) | MIT | 13 | 2026-12-28 | Self-hosted coach over labs, training, food, sleep; declares 300+ MCP tools | an example of how many tools is too many for us |
| [andronaft/health-os](https://github.com/andronaft/health-os) | AGPL-3.0 | 3 | 2026-12-29 | Local record; labs from PDF or photo read by the person's model, review queue, fixed safety checks; 44 tools | **same split of work as ours** |
| [CrankAddict/peakfade](https://github.com/CrankAddict/peakfade) | AGPL-3.0 | 3 | 2026-12-27 | Tracker for GLP-1 and any medicine or supplement; hosted MCP; level chart inside the chat | **dose log and chart card**; same licence |
| [botkin-health/Botkin](https://github.com/botkin-health/Botkin) | AGPL-3.0 | 2 | 2026-12-28 | Companion in Telegram: food by photo or voice, labs, supplements, wearables | Telegram as another chat door |

## Nutrition and training
| Project | Licence | Stars | Last change | What it does |
|---|---|---|---|---|
| [akutishevsky/nutrition-mcp](https://github.com/akutishevsky/nutrition-mcp) | MIT | 134 | 2026-12-28 | Hosted food, water, weight and sleep log with cards in the chat |
| [deadletterq/mcp-opennutrition](https://github.com/deadletterq/mcp-opennutrition) | MIT | 218 | 2026-11-02 | Food composition data |
| [Mason-Levyy/myfitnesspal-mcp](https://github.com/Mason-Levyy/myfitnesspal-mcp) | MIT | 53 | 2026-12-25 | MyFitnessPal log and trends |
| [DuarteSantos8/openGym](https://github.com/DuarteSantos8/openGym) | AGPL-3.0 | 28274 | 2026-12-30 | Workout tracker with an optional MCP server |
| [chrisdoc/hevy-mcp](https://github.com/chrisdoc/hevy-mcp) | MIT | 570 | 2026-12-28 | Hevy workouts and routines |

## Phones and wearables
| Project | Licence | Stars | Last change | Source of the data |
|---|---|---|---|---|
| [neiltron/apple-health-mcp](https://github.com/neiltron/apple-health-mcp) | MIT | 584 | 2026-12-30 | Apple Health, local |
| [the-momentum/apple-health-mcp-server](https://github.com/the-momentum/apple-health-mcp-server) | MIT | 297 | 2026-07-09 | Apple Health |
| [roian6/apple-health-ai-bridge](https://github.com/roian6/apple-health-ai-bridge) | Apache-2.0 | 57 | 2026-12-30 | Apple Health, synced from the phone |
| [PulsHealth/pulshealth](https://github.com/PulsHealth/pulshealth) | Apache-2.0 | 36 | 2026-12-31 | Apple Health to one's own database |
| [soma-intelligence/open-health-sync](https://github.com/soma-intelligence/open-health-sync) | AGPL-3.0 | 104 | 2026-12-27 | Many devices behind one interface |
| [meltforce/FreeReps](https://github.com/meltforce/FreeReps) | MIT | 42 | 2026-12-31 | Self-hosted health data server |
| [Thecimal/quantified-self-mcp](https://github.com/Thecimal/quantified-self-mcp) | MIT | 45 | 2026-12-30 | Own data, with a note on how strong each claim is |
| [shashankswe2020-ux/whoop-mcp](https://github.com/shashankswe2020-ux/whoop-mcp) | MIT | 192 | 2026-12-18 | WHOOP, read only |
| [Mason-Levyy/garmin-personal-mcp](https://github.com/Mason-Levyy/garmin-personal-mcp) | MIT | 114 | 2026-12-30 | Garmin |
| [davidmosiah/google-health-mcp](https://github.com/davidmosiah/google-health-mcp) | MIT | 97 | 2026-12-30 | Google Health, Fitbit |
| [akutishevsky/withings-mcp](https://github.com/akutishevsky/withings-mcp) | MIT | 51 | 2026-12-12 | Withings |

## Reference data, evidence and standards
| Project | Licence | Stars | Last change | What it gives |
|---|---|---|---|---|
| [SidneyBissoli/medical-terminologies-mcp](https://github.com/SidneyBissoli/medical-terminologies-mcp) | MIT | 19 | 2026-12-30 | ICD-11, LOINC, RxNorm, MeSH, ATC, CID-10 (each keeps its own terms of use) |
| [nickjlamb/pubcrawl](https://github.com/nickjlamb/pubcrawl) | MIT | 17 | 2026-12-14 | PubMed, Europe PMC, US and UK drug labels, trials |
| [knorby/open-drug-data-mcp](https://github.com/knorby/open-drug-data-mcp) | Apache-2.0 | 1 | 2026-12-29 | Open drug, supplement and cosmetic data |
| [wso2/fhir-mcp-server](https://github.com/wso2/fhir-mcp-server) | Apache-2.0 | 145 | 2026-11-06 | Any FHIR server |
| [the-momentum/fhir-mcp-server](https://github.com/the-momentum/fhir-mcp-server) | MIT | 102 | 2025-10-23 | FHIR documents |
| [aks129/HealthClawGuardrails](https://github.com/aks129/HealthClawGuardrails) | MIT | 37 | 2026-12-30 | Redaction and audit between AI and FHIR data |
| [thetahealth/Health-Agent-Environment](https://github.com/thetahealth/Health-Agent-Environment) | MIT | 343 | 2026-12-25 | Synthetic patients with known truth and questions, to test health agents: **useful for our tests** |

To check before use, licence not recognised by GitHub: [OHNLP/omop_mcp](https://github.com/OHNLP/omop_mcp) (OMOP concepts), [stackbiomed-mcp-biobench](https://github.com/379173546hotmail-hub/stackbiomed-mcp-biobench) (NIH supplement labels).

## Lists that exist already
| List | Licence | Stars | Last change | Covers |
|---|---|---|---|---|
| [rdmgator12/awesome-healthcare-mcp-servers](https://github.com/rdmgator12/awesome-healthcare-mcp-servers) | CC0-1.0 | 23 | 2026-07-15 | Clinics and hospitals: billing, FHIR, compliance. Includes commercial services |
| [davidmosiah/delx-wellness](https://github.com/davidmosiah/delx-wellness) | MIT | 29 | 2026-12-30 | Mostly the author's own wearable connectors |
| [jrhizor/awesome-nutrition-tracking](https://github.com/jrhizor/awesome-nutrition-tracking) | CC0-1.0 | 158 | 2026-12-30 | Nutrition tracking, not only MCP |

**What is missing.** We found no list of **open source, personal** health software with MCP: records, labs, supplements, protocols, wearables. A new list would not copy an existing one. A fork of the first would start from a clinical and commercial content that we would mostly remove. **Proposal:** a new list, `awesome-open-health-mcp`, CC0, seeded from this page, that links to the three above. Opening the repository and writing to the authors wait for Fabio's yes.

## Commercial services worth knowing
[Kalori](https://kalori.jp/en/mcp/) (food log with cards and undo), [Ziva](https://ziva.fit/) (editable food card), [Phi Longevity](https://github.com/Philongevity/phi-mcp-server) (public package under Apache-2.0, hosted record not open). Details in the [analysis](../review/ai-chat-analysis.md).

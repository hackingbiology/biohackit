# Hacking Biology Foundation / biohack.it

**biohack.it is where a person writes down what they take and do, measures the effect, and shares it.** To measure, one question comes first: which value is normal or optimal, for whom, and who says so? **Biomarkers Range** answers it. One project, two repositories, one register.

| Part | What it does | Where |
|---|---|---|
| **biohack.it** | document, measure, share; the plan of your tests | this repository · [site](https://biohack.it) |
| **Biomarkers Range** | reference and optimal values, each with who says it and for whom; biohack.it uses it at a fixed version | [repository](https://github.com/hackingbiology/biomarkers-range) · [site](https://hackingbiology.github.io/biomarkers-range/) |
| **Register of activity** | what is done in both, day by day, in plain words (English, Italian) | [biohack.it/log](https://biohack.it/log/) |

**Hacking Biology Foundation** è l'**organizzazione** (non-profit; denominazione legale nelle note di copyright: **Associazione Hacking Biology**). **biohack.it** è il **software** e l'**iniziativa**.

Piattaforma open source (AGPL-3.0-or-later) e gratuita dove i biohacker documentano il proprio protocollo
in modo strutturato (cosa prendono/fanno, dosi, timing, cicli) e ne misurano efficacia e sicurezza
tramite biomarcatori, condividendo pubblicamente protocollo e risultati — con una dinamica sociale
tipo "copy-trading" applicata alla salute. Motore etico: riduzione del danno per i principianti.

Fondatore: Fabio. Comunità di riferimento preesistente: [Rapamycin News](https://www.rapamycin.news)
(Discourse). Sito storico dell'organizzazione: https://hackingbiology.com

## Documentazione (`docs/`)

Importata dalla conversazione claude.ai *"Piattaforma biohacking per protocolli e biomarcatori"*
senza upload di file (via browser), più il deck originale dal thread Rapamycin News.

| File | Contenuto | Stato |
|---|---|---|
| `docs/hackingbiology-project-spec.md` | Spec di progetto v0.3 — l'INDICE (service design, moduli M1–M13, analisi tecnica, roadmap, competitivo) | ✅ |
| `docs/getbased-reuse-analysis.md` | Analisi riuso di `get-based` (AGPL) — Tier A/B/C, strategia | ✅ |
| `docs/slides/hacking-biology-project-presentation.pdf` | Deck originale 14 slide (Google Slides pubblico) | ✅ |
| `docs/myagingtests-mappatura-report.md` | Report test pipeline MyAgingTests | ⬜ da importare |
| `docs/protocolengine-analysis.md` | Analisi ProtocolEngine | ⬜ da importare |
| `docs/myagingtests-analysis.md` | Analisi MyAgingTests | ⬜ da importare |
| `docs/bloodwork-layer-analysis.md` | Analisi Blood Layer (Lucis, SiPhox, TestResult, BloodGPT) | ⬜ da importare |
| `docs/lamplit-analysis.md` | Analisi Lamplit | ⬜ da importare |

## Specifica funzionale (OpenSpec)

La specifica funzionale vive in [`openspec/`](openspec/). **Parti da [openspec/REVIEW-GUIDE.md](openspec/REVIEW-GUIDE.md)** per una revisione guidata: 17 capability (domain-model + M1–M13 e affini), 85 requirement / 92 scenari, più flussi di navigazione e wireframe a bassa fedeltà in [`openspec/wireframes/`](openspec/wireframes/). Le decisioni che rivedono lo spec v0.3 e le domande aperte sono raccolte nella review guide.

## Presentazione

Deck in inglese per il **Biohacker track** del TimePie Longevity Forum: [docs/presentation/timepie-forum.html](docs/presentation/timepie-forum.html) (pubblicato come Artifact per revisione condivisa).

## Fonti

- claude.ai chat `79c61f96-5b41-433d-b75c-a898c7339488` (spec + companion analyses)
- Rapamycin News thread: https://www.rapamycin.news/t/hacking-biology-new-member-developing-a-longevity-biohacking-plan-platform/15776
- Slides (Google): `docs.google.com/presentation/d/1_g1nXjKmncs1HnObXAovE6_PRGuHx5psdbx8wN3Pui8`
- Codice da riusare: https://github.com/elkimek/get-based (AGPL-3.0)

## Licenza e copyright

Copyright (C) 2026 Associazione Hacking Biology. Il software è libero, con licenza GNU Affero General Public License versione 3 o successiva (`AGPL-3.0-or-later`): vedi [LICENSE](LICENSE). Chi contribuisce cede il copyright del proprio contributo all'Associazione: vedi [CONTRIBUTING.md](CONTRIBUTING.md).

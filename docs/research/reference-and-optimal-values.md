# Reference and optimal values: state of the art

Knowledge page of the project, for people, AI agents and other software. Asked by Fabio on 2026-12-31. It is changed whenever we learn or decide something: see [History](#history). The values themselves are in [`ranges/`](../../ranges/README.md).

**How far this goes.** Official pages and files were read on 2026-12-31. Points marked (summary) were read only in the summary of a search. "Not found" means that we looked and did not find. Nobody with medical training has reviewed this page.

## 1. In short
1. "Normal" is not one thing. There are **five kinds of values**, with different questions, and mixing them is the most common mistake.
2. **There is no world standard for reference intervals.** Method, population and definition change them. China has official national ones; the Nordic countries have common ones; the United States and the European Union have none for all laboratories that we could find.
3. **"Optimal" has no agreed definition.** We found no body that sets optimal values for longevity. They come from guidelines, from mortality studies or from people, and they disagree.
4. Sex and age are the minimum. **Diseases, medicines and supplements** can change the goal, the expected value, the measurement or the danger limit: four different effects.
5. **Open data exist in pieces.** No project found covers the United States, Europe and China, with several optimal values and with situations. So we **import whole databases that others made**, add only what they do not have, and give back to them.

## 2. Five kinds of values
| Kind | How it is made | Who makes it | What it does not say |
|---|---|---|---|
| **Reference interval** | central 95% of healthy people, from the 2.5th to the 97.5th percentile; the usual guideline asks for at least 120 people in each group [1] | laboratories, manufacturers, national bodies | that inside is healthy: 5 in 100 healthy people are outside |
| **Population percentiles** | where everybody, or a chosen group, falls | health surveys | what is good: common is not the same as healthy |
| **Decision limit** | from outcomes: above or below it a disease is named or an action follows | medical societies | that below it there is no risk |
| **Optimal value** | lowest risk in a study, goal of a guideline, or opinion | nobody has the mandate | that reaching it helps: many come from observation, not from trials |
| **Limit in a situation** | from a guideline or a label, for who has a disease or takes a medicine | medical societies, medicine agencies | anything about people outside that situation |

The international committee on the subject (IFCC C-RIDL) asks laboratories to say clearly whether a number is a reference interval or a decision limit, and to report one or the other [2] (summary).

**The range on the report comes first.** It belongs to the method and the machine that measured the sample. All others are beside it.

## 3. Who is authoritative
### For reference intervals and limits
| Where | Who | What we found |
|---|---|---|
| **China** | National Health Commission | Official standards: WS/T 404 for chemistry, in 10 parts, and WS/T 405 for blood cells; by sex and, where needed, by age. Public files, some only as images. Part 9 was renewed in 2026 [3] |
| **Europe** | Nordic societies (NORIP) | Common intervals for 25 chemistry markers and for blood cells, by sex and age, from about 100 laboratories, 2004 [4]. It is a regional project, used here because no value for the whole Union was found. The European federation (EFLM) has harmonisation in its programme, not a list [5] (summary) |
| **United States** | CDC and its survey NHANES | Public measurements, not intervals. The laboratory or the manufacturer sets the interval |
| **International** | IFCC | A **global database of reference intervals** (GRID) is being built. Its site did not answer on 2026-12-31; it is described as in development [6] (summary). **To follow: it may become the source we need** |
| **Decision limits** | ADA, ACC/AHA, Endocrine Society; ESC/EAS and other European societies; Chinese societies; KDIGO and WHO | by topic. Chinese guidelines: still to be searched |

### For optimal values
| Level | Who | How we show it |
|---|---|---|
| **A** | goal of a medical society | name of the society, for whom |
| **B** | study on mortality or disease | what was measured, in how many people, of which country |
| **C** | a named expert | the name, the words, the page, any interest in selling tests or products |

**Peter Attia** publishes numbers. On his site ApoB has a "ceiling" of about 60 mg/dL [7]. Others attribute to him 20, 30 or 65: only what his own pages say is taken.
**David Sinclair**: we found **no list of values published by him**. The "optimal zones" of InsideTracker, a company he advised, come from an algorithm that is not public, and a journal correction records that the company paid for the study and employed or was advised by its authors [8] (summary).
Commercial lists (OptimalDX and others) are used widely without showing how they were made. Default: not taken.

## 4. What changes a value
### Always
**Sex and age.** In the Chinese standard, creatinine for men is 57–97 µmol/L up to 59 years and 57–111 from 60 to 79; for women 41–73 and 41–81. Some markers do not need the split.
**Method and unit.** The Chinese creatinine values hold only for methods traceable to the reference one. Hematocrit is 0.45 in one country and 45% in another.

### Often
Pregnancy and phase of the cycle, menopause, fasting, time of the day, recent exercise, altitude, smoking, ancestry. For ancestry an open project collects thresholds for people of South Asian origin [9].

### Diseases, medicines, supplements: four different effects
| Effect | What happens | Example | What the software does |
|---|---|---|---|
| **1. Another goal** | the disease changes what is aimed at | the ADA suggests an HbA1c below 7.0–7.5% for healthy older people with diabetes, below 8.0% when health is complex [10] (summary) | shows the goal of the guideline beside the general limit, and says for whom it is |
| **2. Another limit of danger** | the medicine brings its own | hematocrit over 54% during testosterone therapy: the guideline says to stop until it goes down [11] | adds a line to the plan; it does not replace the interval |
| **3. An expected shift** | the body or the medicine moves the value without harm, or this is the wanted effect | creatine can raise creatinine without harm to the kidneys (catalog entry, Bender 2008) | explains it, names a test that helps to tell; **never says that all is well** |
| **4. A disturbed measurement** | the test itself is deceived | biotin with some immunoassays | tells the person to say it to the laboratory; the value is marked as uncertain |

**Rules**
1. A situation **adds** a row. It never deletes or hides the general one.
2. It applies only if the person has recorded that disease, medicine or supplement. If we do not know, we ask or we say so.
3. If two situations disagree, both are shown and the doctor decides.
4. The software describes what the source says. It never tells the person to stop or change a medicine.

**Open data on this: poor.** The large collection of effects of medicines on tests is commercial [12] (summary). What is open: medicine labels (United States, Europe, China), guidelines, and the "marker" rows of the Evipedia entries. So these rows are made one by one, from the substances of the first release.

## 5. What exists already as open data
| Project | What it holds | Licence | Version read | Use |
|---|---|---|---|---|
| [Biokub/longevity-ranges](https://github.com/Biokub/longevity-ranges) | 174 markers and measures, 313 ranges, each with quotation and day; LOINC codes; sex and age; basis: longevity 123, laboratory 111, functional 63 | data CC BY 4.0, code MIT | 0bf7c26, 2026-12-26 | **Best base for optimal values.** One optimal value for each group, so other opinions and situations are missing. New project, one author group, no stars: every row is checked again |
| [nhanes-lab-percentiles](https://github.com/caraulani/nhanes-lab-percentiles) | 479 analytes, percentiles by sex and age, with a subset without common diseases | data CC BY 4.0, code MIT | 1.0.0, 2026-11-25 | **Best base for the United States.** Not an official product |
| [open-masala](https://github.com/masalahealth/open-masala) | 41 rows for people of South Asian origin; level of authority on each; FHIR export | CC BY 4.0 | 64f859b, 2026-07-11 | model for ancestry and for levels of authority |
| [biomarkers-for-longevity](https://github.com/zsolt-dev/biomarkers-for-longevity) | 44 markers with **several named sources each**: Attia 31, OptimalDX 21 | LGPL-3.0 | last change January 2024 | right idea, but it rests on a private document: not a source |
| [get-based](https://github.com/elkimek/get-based) | reference and optimal ranges inside the code | AGPL-3.0 | 2026-12-28 | comparison only: our catalog shows sources, there we found none beside the numbers looked at |
| CALIPER (Canada) | children and adolescents | terms not found | – | not for the first release |
| **Evipedia**, already in our catalog | 5,493 marker rows, 4,327 with a number | CC BY 4.0 | loaded 2026-12-29 | **says which markers matter for a substance, not which value is right**: for ferritin 66 rows give 38 different texts, and ordinary laboratory ranges stand in the column of the optimal ones |
| Wikipedia, "Reference ranges for blood tests" | many markers, some by sex, with notes | CC BY-SA | read 2026-12-31 | to find sources, never as the source |

### Imported on 2026-12-31
| | Longevity Ranges | NHANES Lab Percentiles |
|---|---|---|
| Rows | 324 | 573 |
| Markers | 174 | 47 of those 174 |
| Of 45 measures that match our 40 indicators | all 45 | 28 |
| Whose numbers are they | see below | measurements of the United States health survey, run by the CDC |

**Where the 324 rows of Longevity Ranges come from** (sorted by a program on the words of the source, so the counts are approximate):

| Kind of source | All | On our indicators |
|---|---|---|
| studies in journals (NEJM, Lancet, European Heart Journal, JAMA and others) | 115 | 30 |
| health bodies and medical societies (WHO, KDIGO, ESC/EAS, AHA/ACC, ADA, IDF, NCEP, AGA) | 60 | 32 |
| laboratories of the United States (mostly Mayo Clinic Laboratories) | 66 | 7 |
| functional medicine and commercial lists | 70 | 20 |
| a named expert (Attia) | 3 | 3 |
| other | 10 | 4 |

**What this means.** The two projects are containers: the authority is of the source inside each row. So a row is shown with that source, never as "according to Longevity Ranges".
- **Kept out by default:** functional medicine and commercial lists.
- **To renew:** some guidelines are old. NCEP is of 2001; the ESC/EAS one is of 2019, and an update of 2025 exists; for the AHA/ACC one of 2018 a new one came out in 2026.
- **Not verifiable by a program:** in 52 rows (24 markers) at least one number is not in the quotation. Read one by one: almost all are conversions of units, or "below 55" written as 54, and their notes say so. No error was found this way.
- **Reproducible as software: yes.** On 2026-12-31 a clean build from their sources gave JSON, CSV and FHIR files identical to the published ones, byte for byte. What cannot be repeated by a program yet is the step from the source to the number. We asked them: see the ticket.
- **Missing:** China; common intervals for Europe; limits that hold with a medicine or a disease. These are our 15 rows, and the next ones.

**Standard formats.** HL7 FHIR has the right place for this: `ObservationDefinition.qualifiedValue` holds range, sex, age, population, a text condition and a category (`reference`, `critical`, `absolute`) [13]. It has **no category for "optimal"** and no field for the person who says it, so an export to FHIR loses something. LOINC names the test and holds no ranges.

## 6. What we do
1. **Import first.** Whole databases, at a fixed version, no number changed (`ranges/fetch.py`). We write a row only when nobody has it.
2. **A module of its own**, [`ranges/`](../../ranges/README.md): data in JSON, a program that checks it, a catalog for people and AI. It depends on nothing else, so it can become a separate repository.
3. **It fills the site**, and is not typed again: the loader of the first release (`seed_reference`, change `mvp1-first-release`) reads only `reviewed` rows.
4. **Order**: the indicators of the first usable slice, then the 40.
   For each: China, Europe, United States; then decision limits; then optimal values of level A, B, C; then the situations of the substances in the catalog.
5. **Ask several AIs in the same way** ([`ranges/ask/`](../../ranges/ask/README.md)): to find sources and disagreements, never to decide a number.
6. **Take and give back**: rows from longevity-ranges and NHANES are taken with their quotation, read again, and corrections are offered to the authors, when Fabio agrees.
7. **It updates itself, with a brake.** A weekly job without AI fetches each source, compares it with the stored fingerprint and lists what changed. A number never changes alone: a changed source makes the row `contested` until somebody reads it.

## 7. What the person sees
> **Hematocrit 0.48** · your laboratory: 0.40–0.52
> China 0.40–0.50 · Europe 0.395–0.500 · United States, measured 0.38–0.49
> You recorded testosterone: the Endocrine Society sets a limit of 54% during the therapy.
> Optimal: no value with a source.

(The person, the value and the laboratory range are invented.)

- Never one single verdict, never an average.
- "Optimal" always with a name: "optimal **according to** …".
- Each number opens its source, quotation, population and day.

## 8. Changes this asks of the project
- **Specification `biomarkers-and-labs`** asks every optimal range for population, endpoint and grade of evidence. A person's opinion has none. New rule needed: level C is shown as an opinion with its name, and never as "the" optimal range.
- **Several optimal ranges** for one marker are shown together. Today the code picks one (Q49).
- **Rows with a situation**: the first reference-data design refuses them (Q2868). They get their own kind, `context_limit`, so the refusal for general thresholds stays.
- **Europe**: NORIP is Nordic, not of the Union. Accepted for now and named as such.

## 9. Open questions
1. Is NORIP good enough as "Europe", until a wider source exists?
2. Which experts do we list besides Attia? Each needs numbers on his or her own pages.
3. Licence of our selection: CC BY 4.0?
4. When does the module get its own repository? Proposed: when the first 10 indicators are reviewed.
5. Who does the second reading? A person with medical training would give it much more weight.

## Sources
1. CLSI EP28-A3c, through [this guide](https://analyse-it.com/learn/choosing-a-reference-interval-method) (summary; the guideline itself is sold)
2. [Ozarda and others, IFCC C-RIDL, 2018](https://www.researchgate.net/publication/326634570) (summary)
3. [WS/T 404.5—2015](https://www.nhc.gov.cn/ewebeditor/uploadfile/2015/05/20150504152412571.pdf), [WS/T 404.9—2026](https://download.clinet.cn/clinet/WST%20404.9%E2%80%942026-20260612152247997.pdf), [WS/T 405—2012](https://www.nhc.gov.cn/ewebeditor/uploadfile/2013/01/20130109171100186.pdf)
4. [NORIP, chemistry](http://nyenga.net/norip/SJCLI/final/main.pdf), [blood cells](http://nyenga.net/norip/SJCLI/final/hem.pdf)
5. [EFLM newsletter, 2026](https://www.eflm.eu/upload/newsletters/100-2026-Mar-Apr-EuroLabNews.pdf) (summary)
6. [IFCC, task force TF-GRID](https://ifcc.org/executive-board-and-council/eb-task-forces/task-force-on-global-reference-interval-database-tf-grid/) (summary)
7. [Peter Attia, ApoB](https://peterattiamd.com/early-and-aggressive-lowering-of-apob/)
8. [Correction, Scientific Reports](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6221874/) (summary)
9. [Open Masala](https://github.com/masalahealth/open-masala)
10. [ADA, older adults, 2026](https://doi.org/10.2337/dc26-s013) (summary)
11. [Endocrine Society, testosterone, 2018](https://doi.org/10.1210/jc.2018-00229)
12. [Drug interference with laboratory tests, review](https://pmc.ncbi.nlm.nih.gov/articles/PMC10152617/) (summary)
13. [HL7 FHIR R5, ObservationDefinition](https://hl7.org/fhir/R5/observationdefinition-definitions.html)

## History
- 2026-12-31: first version. Then, on Fabio's word ("rebuild as little as possible"): 897 rows imported from two projects, 15 of our own for China, Europe and one medicine. None reviewed yet.

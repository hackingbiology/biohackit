# Monitoring rules: what the official sources say

**No row on this page is reviewed, loaded or in use.** An AI (Claude Code, `claude-opus-5-6`) read the
sources and wrote the proposals. A separate AI run, which did not write them, gives the verdicts later
(task r1 part 2b). Nothing here is advice.

Task r1 part 1 of `openspec/changes/m05-daily-log-measurement-planning/`, for
[#8](https://github.com/hackingbiology/biohackit/issues/8) and
[#715](https://github.com/hackingbiology/biohackit/issues/715). It covers the 8 substances of the first
slice. All sources were read on 2027-01-01.

## Result

| Substance | Proposed rows | Sentences that wait |
|---|---|---|
| metformin | 1: vitamin B12, every 2 to 3 years (United States) | 5: eGFR (2), HbA1c, blood glucose, blood count |
| rapamycin | 0 | 7: blood fats, protein in urine, renal function, sirolimus in blood (4) |
| statins | 0 | 9: CK, liver enzymes (4), blood fats (4) |
| testosterone | 0 | not looked for: it waits for task 6.1 of `mvp1-first-release` |
| creatine, omega-3, vitamin D, berberine | 0 | 0 |

The rows and the waiting sentences are in [`m05-rules/first-slice.json`](m05-rules/first-slice.json).

**The one proposed row holds only the sentence of the United States** (`area`: `us`). For vitamin B12 the
United States and the European Union say different things (below). Q3973 asked whether a rule names its
area. It is answered: yes, and the plan shows each area by name. The row is still not reviewed and not
loaded.

## Method

1. **Fetch.** `python3 tools/reference/fetch_label.py ADDRESS` reads a label in XML from its official
   address. It keeps the plain text in `data/vendor/labels/`, which git ignores, with address, version,
   day, SHA-256 and licence. It asks only three hosts, over https, and refuses redirects, PDF files and XML
   with a document type declaration. A raised figure is written with `^`: "m^2".
2. **Propose.** An AI wrote each row, with the sentence that supports it. A row is proposed only for an
   analyte with a code in `backend/terminology/seed/`. No analyte stands for another one: creatinine is not
   eGFR, and "renal function" is neither.
3. **Check by code.** `backend/.venv/bin/python tools/reference/check_proposals.py` finds each quotation and
   each interval in the stored text, and compares the hash. It gives no verdict. It needs the texts, so run
   step 1 first with the addresses of the file. When a label gets a new version the check fails, and the
   sentence must be read again.

Some labels of the United States end with a part for patients. Where it only repeats, in other words, a
test that is already in the tables (kidneys, liver, blood fats, sirolimus in blood), it is not listed again.

**What the words mean here**
- *Not found*: the source named was read, and it says nothing on this.
- *Not read*: the source did not answer, or not in a form that could be used. It may say something.
- *Read by eye*: the document is a PDF, which the program does not read. The AI read its pages and copied
  the sentence. **Code did not check these quotations**, so no row comes from them (Q3975).

## Metformin

| Analyte | United States | European Union | China |
|---|---|---|---|
| vitamin B12 | "Measure hematologic parameters on an annual basis and vitamin B12 at 2 to 3 year intervals in patients on metformin hydrochloride tablets and manage any abnormalities" [U1] | "In case of suspicion of vitamin B12 deficiency (such as anaemia or neuropathy), vitamin B12 serum levels should be monitored. Periodic vitamin B12 monitoring could be necessary in patients with risk factors for vitamin B12 deficiency." [E1], by eye | not read |
| eGFR | "Before initiating metformin hydrochloride tablets, obtain an estimated glomerular filtration rate (eGFR)." "Obtain an eGFR at least annually in all patients taking metformin hydrochloride tablets." [U1] | "A GFR should be assessed before initiation of treatment with metformin containing products and at least annually thereafter. In patients at an increased risk of further progression of renal impairment and in the elderly, renal function should be assessed more frequently, e.g. every 3-6 months." [E1, E2], by eye | not read |
| blood count | the first sentence above: "on an annual basis" [U1] | not found in the pages read of E1 (2 to 8) and in E2 | not read |
| HbA1c | In the part for patients: "Your healthcare provider will check your diabetes with regular blood tests, including your blood sugar levels and your hemoglobin A1C." [U1] | not found in the pages read of E1 (2 to 8) and in E2 | not read |
| blood glucose | the same sentence [U1] | Only together with other medicines, such as glucocorticoids and diuretics: "The patient should be informed and more frequent blood glucose monitoring performed, especially at the beginning of treatment with such medicinal products." [E1]. In the leaflet, on other medicines: "You may need more frequent blood glucose and kidney function tests" [E2]. By eye | not read |

- **They differ on vitamin B12.** The United States give an interval for all patients. The European Union
  gives none, and speaks of a suspicion or of risk factors. Neither is chosen: a rule names its area, and
  the plan shows each one (Q3973). There is no row of the European Union yet, because code did not check
  its text (Q3975); until then the page says that we hold none.
- E1 is a tablet with linagliptin and metformin. E2 is the text that EMA asked for in every product
  with metformin. E2 does not speak of vitamin B12.
- eGFR, the blood count, HbA1c and blood glucose are not loaded, so their sentences wait. The sentence on
  HbA1c and blood glucose names two analytes, so it is in the file twice. It says "regular" and gives no
  interval.
- E1 also asks for blood glucose in a person who becomes ill during the treatment. That is not a periodic
  test, so it is not in the table.

## Rapamycin (sirolimus)

Both labels are for people with a transplanted kidney or a rare lung disease.

| Analyte | United States | European Union | China |
|---|---|---|---|
| blood fats | "Any patient who is administered sirolimus should be monitored for hyperlipidemia." [U2] | "Patients administered Rapamune should be monitored for hyperlipidaemia using laboratory tests" [E3], by eye | not read |
| protein in urine | "Periodic quantitative monitoring of urinary protein excretion is recommended." [U2] | the same sentence [E3], by eye | not read |
| renal function | "Renal function should be closely monitored during the co-administration of sirolimus with cyclosporine" [U2] | "Renal function should be monitored during concomitant administration of Rapamune and ciclosporin." [E3], by eye | not read |
| sirolimus in blood | "Therapeutic drug monitoring is recommended for all patients (2.5, 5.17)." For the lung disease: "Sirolimus whole blood trough concentrations should be measured in 10–20 days", then "Once a stable dose is achieved, therapeutic drug monitoring should be performed at least every three months." For a transplanted kidney: "Sirolimus trough concentrations should be monitored at least 3 to 4 days after a loading dose(s)." [U2] | "Optimal therapy requires therapeutic concentration monitoring of the medicinal product in all patients." For the lung disease: "Sirolimus whole blood trough concentrations should be measured in 10 to 20 days", then "Once a stable dose is achieved, therapeutic drug monitoring should be performed at least every 3 months." For a transplanted kidney: "Sirolimus trough concentrations should be monitored at least 3 to 4 days after a loading dose(s)." After a change of form or tablet strength: "It is recommended that a trough concentration be taken 1 or 2 weeks after switching formulations or tablet strength". With severe hepatic impairment: "monitoring should be performed every 5 to 7 days until 3 consecutive trough levels have shown stable concentrations of sirolimus" [E3], by eye | not read |

- **No row.** No sentence asks for an analyte that is loaded. Creatinine is loaded, but the labels say
  "renal function", and their warnings ask for it together with another drug, which a rule cannot say
  (Q3979). The chapter on studies of U2 also says "Renal function should be monitored", and refers to that
  warning.
- **Sirolimus in blood**: the two areas give the same times for the lung disease and after a loading dose.
- The pages read of E3 are 2 to 9.

## Statins

The catalog entry is the whole class. Each label is of one drug.

| Analyte | United States | European Union | China |
|---|---|---|---|
| CK | **Lovastatin**: "Periodic CK determinations may be considered in patients starting therapy with lovastatin or whose dose is being increased, but there is no assurance that such monitoring will prevent myopathy." [U3]. **Atorvastatin, rosuvastatin, simvastatin**: no routine measurement found; each says to stop the drug "if markedly elevated CK levels occur" [U4, U5, U6] | **Atorvastatin**, text of 2006: "A creatine phosphokinase (CPK) level should be measured before starting statin treatment in the following situations", then a list such as renal impairment. With muscle symptoms: "their CPK levels should be measured" [E4], by eye | not read |
| liver enzymes | **Lovastatin**: "It is recommended that liver enzyme tests be obtained prior to initiating therapy with lovastatin and repeated as clinically indicated." [U3]. **Atorvastatin**: "Consider liver enzyme testing before LIPITOR initiation and when clinically indicated thereafter." [U4]. **Rosuvastatin**: "Consider liver enzyme testing before CRESTOR initiation and when clinically indicated thereafter." [U5]. **Simvastatin**: "Consider liver enzyme testing before ZOCOR initiation and when clinically indicated thereafter." [U6] | **Atorvastatin**, text of 2006: "Liver function tests should be performed before the initiation of treatment and periodically thereafter." [E4], by eye | not read |
| blood fats | **Lovastatin**: "Cholesterol levels should be monitored periodically" [U3]. **Atorvastatin**: "Assess LDL-C when clinically appropriate, as early as 4 weeks after initiating LIPITOR, and adjust the dosage if necessary." [U4]. **Rosuvastatin**: "Assess LDL-C when clinically appropriate, as early as 4 weeks after initiating CRESTOR, and adjust the dosage if necessary." [U5]. **Simvastatin**: "Assess LDL-C when clinically appropriate, as early as 4 weeks after initiating ZOCOR, and adjust the dosage if necessary." [U6] | not looked for | not read |

- **No row, although CK is loaded.** Of four labels of the United States only that of lovastatin speaks of
  periodic CK. A rule on the class would show it to people who take another statin, whose label does not
  say it (Q3972).
- All four labels of the United States speak of liver enzyme tests before the start and when clinically
  indicated, and of a blood fats test. Those analytes are not loaded, so the sentences wait.
- Tests for another medicine taken together, such as INR with warfarin, are in these labels too. They
  are not listed here.
- E4 is old. The text in force today may differ: it was not read.

## Testosterone

Not looked for, in any of the three areas. Its catalog entry is a procedure, so a rule cannot reach it
before task 6.1 of `mvp1-first-release`.

## Creatine, omega-3, vitamin D, berberine

These entries are supplements. What was looked for is a sentence of an official source on which test to do,
and when, while taking the supplement.

| Substance | United States | European Union | China |
|---|---|---|---|
| creatine | not found in DailyMed: the 4 labels that its search gives are mixtures of many ingredients | not read: EFSA | not read |
| omega-3 | not found for a supplement; a prescription medicine has sentences (below) | not read: EFSA | not read |
| vitamin D | not found for a supplement; a prescription medicine has sentences (below). The NIH fact sheet was not read | not read: EFSA | not read |
| berberine | not found in DailyMed: its one label [U9] holds only the name of the product | not read: EFSA | not read |

**Prescription medicines with the same substance.** They have another dose and are for a disease, so no row
and no waiting sentence is taken from them (Q3977):
- Lovaza, omega-3-acid ethyl esters, for very high triglycerides: "LDL-C levels should be monitored
  periodically during therapy with LOVAZA." [U7]
- Ergocalciferol, 50,000 units, for rickets and hypoparathyroidism: "Blood calcium and phosphorous
  determinations must be made every 2 weeks or more frequently if necessary." [U8]

## Sources

United States, DailyMed. Each address is
`https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/<identifier>.xml`. The hash is that of the
extracted text.

| | Label | Identifier | Version | SHA-256 begins |
|---|---|---|---|---|
| U1 | metformin hydrochloride tablets, Westminster; the one that a demo persona takes | `583dac53-65e7-4710-912a-ecd89d07ad03` | 3, 2026-12-03 | `22023b39bbf1` |
| U2 | sirolimus tablets, Mylan | `5908cd1a-fc5a-462f-99ed-1d8983e253c9` | 22, 2026-03-26 | `93dd708f1f21` |
| U3 | lovastatin tablets, Lupin; the one that a demo persona takes | `df7ddf4f-d569-431e-81f1-9129d7043150` | 18, 2026-11-03 | `62154d5137a5` |
| U4 | Lipitor (atorvastatin), Viatris | `a60cc18b-0631-4cf0-b021-9f52224ece65` | 8, 2024-04-15 | `26f3bcba8e3f` |
| U5 | Crestor (rosuvastatin), AstraZeneca | `325a5d0e-9a72-4015-9fcd-1655fb504cee` | 19, 2026-09-23 | `fb1abb494435` |
| U6 | Zocor (simvastatin), Organon | `8f55d5de-5a4f-4a39-8c84-c53976dd6af9` | 11, 2025-03-28 | `b29660d8f5e2` |
| U7 | Lovaza, Waylis | `21cfa4ce-0b05-47ed-b268-339eb1b83b75` | 4, 2026-10-30 | `53ebf2546a21` |
| U8 | ergocalciferol capsules, Bionpharma | `2a8d73d6-9991-401b-ab8b-81f22e5a0695` | 8, 2026-11-30 | `b1d5ca3481ef` |
| U9 | berberine hydrochloride granules, K. Patel | `1b15680b-4e0c-f410-e063-6394a90a79d4` | 2, 2026-01-09 | `042684025781` |

European Union, EMA. Each address begins with `https://www.ema.europa.eu/en/documents/`. The hash is that
of the PDF file.

| | Document | Address | SHA-256 begins |
|---|---|---|---|
| E1 | Jentadueto, product information, pages 2 to 8 | `product-information/jentadueto-epar-product-information_en.pdf` | `41f5c58f584e` |
| E2 | Metformin, referral under article 31, annex III, whole | `referral/metformin-article-31-referral-annex-iii_en.pdf` | `29fd8df88933` |
| E3 | Rapamune, product information, pages 2 to 9 | `product-information/rapamune-epar-product-information_en.pdf` | `822914cb553b` |
| E4 | Sortis (atorvastatin), referral of 2006, annexes, pages 1 to 20 | `referral/sortis-article-6-12-referral-annex-i-ii-iii_en.pdf` | `70cbc268a253` |

**Not read**

| Source | What it answered to a program |
|---|---|
| NMPA, `https://www.nmpa.gov.cn/` | 412, a page that asks for a browser |
| National Health Commission of China, `https://www.nhc.gov.cn/` | 412 |
| SAMR of China, `https://www.samr.gov.cn/` | 403 |
| CDE of China, `https://www.cde.org.cn/` | its first page answered; no label was looked for there |
| NIH ODS, fact sheet on vitamin D; the other fact sheets were not tried | 403, a page that asks for a browser |
| EFSA, opinion 8145 on vitamin D | sent on to the publisher, which answered 403 |
| EFSA, opinion 2815 on EPA and DHA | 429, too many requests |
| EFSA, creatine and berberine | only a web search, no document opened |
| EMA, Crestor, referral annex III | 429, too many requests |

No block was bypassed. Who can read these sources is an open question (Q3976).

## Licences and terms

| Host | What was read | Recorded as |
|---|---|---|
| DailyMed | [NLM policies](https://www.nlm.nih.gov/web_policies.html): "Works produced by the U.S. government are not subject to copyright protection in the United States." But the companies write the labels, and "NLM cannot guarantee the copyright status for any item." | unknown (Q3974) |
| EMA | [Legal notice](https://www.ema.europa.eu/en/about-us/about-website/legal-notice): documents "may be reproduced and / or distributed, totally or in part, irrespective of the means and / or the formats used, for non-commercial and commercial purposes, provided that EMA is always acknowledged as the source of the material"; not for content of third parties | allowed, with EMA named |
| NMPA | nothing | unknown |

So the repository holds only the quotations, never the text of a label.

# Reference data of the first release: what is there and what is missing

For [#715](https://github.com/hackingbiology/biohackit/issues/715), task 0.1 of
`openspec/changes/mvp1-first-release/`. The lists are in
`backend/terminology/data/mvp1_set.json`: 40 indicators and 51 substances. Being on a list is
not advice.

This page will also hold the proposed rows, those not found and those contested (design 5). So far
it holds the codes and units of 38 analytes examined in two parts (next two sections): 15 are
loaded, 23 are left out. 6 are not examined yet. No range, threshold or rule has been proposed.

## The first 15 analytes: which code (task 0.2, part 1)

Read by a script on 2027-01-01 in `LoincTable/Loinc.csv` of LOINC release 2.83, on the build host.
The release is not committed. 4 analytes are loaded, 11 are left out.

**How a code was chosen**

1. Candidates are the `ACTIVE`, quantitative codes for one sample (`TIME_ASPCT` is `Pt`) of serum or
   plasma; of blood for HbA1c (Q3849). Codes of another blood specimen are only counted. Codes tied
   to dialysis, a drug, a challenge or a numbered sample are not candidates and are not listed.
2. A code for mass and one for moles are the same analyte in two kinds of unit. A row holds one, so
   the more common in the release (`COMMON_TEST_RANK`) is taken; the other unit needs a conversion
   with its source (part 2) (Q3848).
3. For that kind of unit, if more than one code is left (method, fasting, calculated, total or free,
   another form), the analyte is **not loaded** (Q2853, Q3847).
4. The unit is the one that the release gives for that code (`EXAMPLE_UCUM_UNITS`). It fits the
   property of the code: mass for each volume (`MCnc`), or enzyme activity for each volume (`CCnc`).

**Loaded**

| Analyte | Code | Property | Unit | Why it is the only one |
|---|---|---|---|---|
| creatinine | `2160-0` | `MCnc` | mg/dL | The only one in mass. The one with a method (`103616-9`) is in moles. Codes for a baseline sample or before and after dialysis exist, and the name asks for none of them |
| high-sensitivity CRP | `30522-7` | `MCnc` | mg/L | The name states the method; `1988-5` does not have it |
| CK | `2157-6` | `CCnc` | U/L | The only one for the whole enzyme. Codes for a part of it (such as CK-MB) are other tests |
| B12 | `2132-9` | `MCnc` | pg/mL | The only one in mass for vitamin B12. Binding capacity and holotranscobalamin ("active B12") are other tests |

**Left out**

| Analyte | Codes that fit equally | What differs |
|---|---|---|
| HbA1c | `4548-4`, `17856-6`, `4549-2`, `17855-8`, `62388-4` | method |
| glucose | `2345-7`, `1558-6`, and those with the hours of fasting | fasting |
| HDL | `2085-9`, `49130-8`, `18263-4` | method, preparation |
| LDL | `13457-7`, `18262-6`, `2089-1` and others | calculated or measured |
| triglycerides | `2571-8`, `3048-6`, `1644-4`, `12951-0` | fasting, calculated |
| ApoB | `1884-6`, `1871-3` | form: the release gives "ApoB" as a name of both (Q3850) |
| ALT | `1742-6`, `1743-4`, `1744-2` | method (added P-5'-P) |
| ferritin | `2276-4`, `20567-4` | method |
| vitamin D | `1989-3`, `62292-8`, `83070-3` | D3 alone or D2 and D3, method |
| TSH | `3016-3`, `11579-0`, `11580-8` | detection limit |
| testosterone | `2986-8`, `2991-8`, `49041-7`, `105121-8` and others | total or free, method |

Some of these codes are used by the invented people of the demo. That is no proof, and those rows
keep the source "Synthetic demo data".

**All the candidates**, each with its LOINC short name and the unit in the release:

- **HbA1c** (9; 0 more in other blood specimens): `4548-4` HbA1c MFr Bld (%); `17856-6` HbA1c MFr Bld HPLC (%); `41995-2` HbA1c Bld-mCnc (g/dL); `17855-8` HbA1c MFr Bld Calc (%); `59261-8` HbA1c per IFCC-RMP for CDT SFr Bld (mmol/mol); `71875-9` HbA1c MFr.DF Bld; `4549-2` HbA1c MFr Bld Elph (%); `62388-4` HbA1c MFr Bld JDS/JSCC (%); `96595-4` HbA1c MFr DBS (%)
- **glucose** (11; 26 more in other blood specimens): `2345-7` Glucose SerPl-mCnc (mg/dL); `1558-6` Glucose p fast SerPl-mCnc (mg/dL); `17865-7` Glucose p 8h fast SerPl-mCnc (mg/dL); `1547-9` Glucose BS SerPl-mCnc (mg/dL); `14749-6` Glucose SerPl-sCnc (mmol/L); `1554-5` Glucose p 12h fast SerPl-mCnc (mg/dL); `10450-5` Glucose p 10h fast SerPl-mCnc (mg/dL); `14768-6` Glucose BS SerPl-sCnc (mmol/L); `14769-4` Glucose pre 12h fast SerPl-sCnc (mmol/L); `14771-0` Glucose p fast SerPl-sCnc (mmol/L); `1550-3` Glucose pre 12h fast SerPl-mCnc (mg/dL)
- **HDL** (5; 1 more in other blood specimens): `2085-9` HDLc SerPl-mCnc (mg/dL); `18263-4` HDLc SerPl.Ultracent-mCnc (mg/dL); `14646-4` HDLc SerPl-sCnc (mmol/L); `49130-8` HDLc SerPl Elph-mCnc (mg/dL); `12772-0` HDLc SerPl Elph-aCnc ([arb'U]/mL)
- **LDL** (13; 1 more in other blood specimens): `13457-7` LDLc SerPl Calc-mCnc (mg/dL); `2089-1` LDLc SerPl-mCnc (mg/dL); `18262-6` LDLc SerPl Direct Assay-mCnc (mg/dL); `18261-8` LDLc SerPl.Ultracent-mCnc (mg/dL); `22748-8` LDLc SerPl-sCnc (mmol/L); `49132-4` LDLc SerPl Elph-mCnc (mg/dL); `39469-2` LDLc SerPl Calc-sCnc (mmol/L); `55440-2` LDLc-R SerPl VAP-mCnc (mg/dL); `12773-8` LDLc SerPl Elph-aCnc ([arb'U]/mL); `100733-5` LDLc cor Lpa Cholest (mg/dL); `69419-0` LDLc SerPl Direct Assay-sCnc (mmol/L); `96258-9` LDLc SerPl Mart-Hopk-sCnc (mmol/L); `96259-7` LDLc SerPl Mart-Hopk-mCnc (mg/dL)
- **triglycerides** (8; 3 more in other blood specimens): `2571-8` Trigl SerPl-mCnc (mg/dL); `12951-0` Trigl SerPl Calc-mCnc (mg/dL); `14927-8` Trigl SerPl-sCnc (mmol/L); `3048-6` Trigl p fast SerPl-mCnc (mg/dL); `1644-4` Trigl p 12h fast SerPl-mCnc (mg/dL); `30524-3` Trigl p 12h fast SerPl-sCnc (mmol/L); `47210-0` Trigl p fast SerPl-sCnc (mmol/L); `94865-3` Trigl Glycer cor Ser-mCnc (mg/dL)
- **ApoB** (5; 0 more in other blood specimens): `1884-6` Apo B SerPl-mCnc (mg/dL); `1871-3` Apo B100 SerPl-mCnc (mg/dL); `1872-1` Apo B150 SerPl-mCnc (mg/dL); `1873-9` Apo B48 SerPl-mCnc (mg/dL); `76482-9` Apo B SerPl-sCnc (umol/L)
- **creatinine** (3; 6 more in other blood specimens): `2160-0` Creat SerPl-mCnc (mg/dL); `14682-9` Creat SerPl-sCnc (umol/L); `103616-9` Creat SerPl LC/MS/MS-sCnc (umol/L)
- **ALT** (3; 4 more in other blood specimens): `1742-6` ALT SerPl-cCnc (U/L); `1743-4` ALT SerPl w P-5'-P-cCnc (U/L); `1744-2` ALT SerPl w/o P-5'-P-cCnc (U/L)
- **high-sensitivity CRP** (5; 5 more in other blood specimens): `1988-5` CRP SerPl-mCnc (mg/L); `30522-7` CRP SerPl HS-mCnc (mg/L); `35648-5` CRP Quint SerPl Qn HS; `76485-2` CRP SerPl-sCnc (nmol/L); `76486-0` CRP SerPl HS-sCnc (nmol/L)
- **ferritin** (3; 2 more in other blood specimens): `2276-4` Ferritin SerPl-mCnc (ng/mL); `20567-4` Ferritin SerPl IA-mCnc (ng/mL); `14723-1` Ferritin SerPl-sCnc (pmol/L)
- **vitamin D** (12; 4 more in other blood specimens): `1989-3` 25(OH)D3 SerPl-mCnc (ng/mL); `62292-8` 25(OH)D3+25(OH)D2 SerPl-mCnc (ng/mL); `49054-0` 25(OH)D2 SerPl-mCnc (ng/mL); `1990-1` Vitamin D3 SerPl-mCnc (ng/mL); `35365-6` Vit D+metab SerPl-mCnc (ng/mL); `14635-7` 25(OH)D3 SerPl-sCnc (nmol/L); `68438-1` 25(OH)D3+25(OH)D2 SerPl-sCnc (nmol/L); `33958-0` Vitamin D3 SerPl-sCnc (nmol/L); `46269-7` 25(OH)D2 SerPl-sCnc (nmol/L); `60493-4` Calcidiol+Calciferol SerPl-sCnc (nmol/L); `83070-3` 25(OH)D3+25(OH)D2 SerPl IA-mCnc (ng/mL); `83071-1` 25(OH)D3+25(OH)D2 SerPl IA-sCnc (nmol/L)
- **TSH** (4; 3 more in other blood specimens): `3016-3` TSH SerPl-aCnc (m[IU]/L); `11579-0` TSH SerPl DL<=0.05 mIU/L-aCnc (m[IU]/L); `11580-8` TSH SerPl DL<=0.005 mIU/L-aCnc (m[IU]/L); `14999-7` TSH BS SerPl-aCnc (m[IU]/L)
- **testosterone** (22; 1 more in other blood specimens): `2986-8` Testost SerPl-mCnc (ng/dL); `2991-8` Testost Free SerPl-mCnc (pg/mL); `2990-0` Testosterone.free+WB SerPl-mCnc (ng/dL); `49041-7` Testost SerPl DL<=1.0 ng/dL-mCnc (ng/dL); `49042-5` Testost Free SerPl DL<=1.0 ng/dL-mCnc (pg/mL); `14914-6` Testost Free SerPl-sCnc (pmol/L); `25987-9` Testost Free SerPl RIA-sCnc (mmol/L); `14913-8` Testost SerPl-sCnc (nmol/L); `21555-8` Testost SHBG adj SerPl-mCnc (ng/dL); `58835-0` Testost BS SerPl-mCnc (ng/mL); `103227-5` Testost Free SerPl Calc-mCnc (pg/mL); `105121-8` Testost SerPl LC/MS/MS-mCnc (ng/dL); `17686-7` Testost Wkly Bnd SerPl-mCnc (pg/mL); `30123-4` Testost Bnd SerPl-mCnc (ng/dL); `41018-3` Testosterone.free+WB SerPl-sCnc (nmol/L); `51005-7` Testosterone.free+WB SerPl HS-mCnc (ng/dL); `55519-3` Testost BS SerPl-sCnc (nmol/L); `70239-9` Testost SerPl DL<= 3.47 pmol/L-sCnc (pmol/L); `70240-7` Testost Free SerPl DL<= 3.47 pmol/L-sCnc (pmol/L); `83115-6` Testost SerPl IA-sCnc (nmol/L); `83116-4` Testost SerPl IA-mCnc (ng/mL); `96559-0` Testost Free SerPl Calc-sCnc (pmol/L)
- **CK** (1; 1 more in other blood specimens): `2157-6` CK SerPl-cCnc (U/L)
- **B12** (2; 1 more in other blood specimens): `2132-9` Vit B12 SerPl-mCnc (pg/mL); `14685-2` Vit B12 SerPl-sCnc (pmol/L)

## 23 more analytes: which code (task 0.2, part 2a)

Read by a script on 2027-01-01 in the same file of the same release (2.83), with the same 4 steps.
These are the analytes measured in serum or plasma. 11 are loaded, 12 are left out.

**Loaded**

| Analyte | Code | Property | Unit | Why it is the only one |
|---|---|---|---|---|
| Lp(a) | `10835-7` | `MCnc` | mg/dL | The only one in mass. `43583-4` is in moles and less common in the release (Q3925) |
| GGT | `2324-2` | `CCnc` | U/L | The only one |
| alkaline phosphatase | `6768-6` | `CCnc` | U/L | The only one for the whole enzyme. Codes for a part of it (bone, liver, intestine and others) are other tests, as for CK (Q3926) |
| cystatin C | `33863-2` | `MCnc` | mg/L | The only one |
| uric acid | `3084-1` | `MCnc` | mg/dL | The only one in mass. The release calls it urate and gives "Uric acid" as another name |
| iron | `2498-4` | `MCnc` | ug/dL | The only one in mass. Binding capacity and saturation are other tests |
| folate | `2284-8` | `MCnc` | ng/mL | The only one in mass. 5-methyltetrahydrofolate is another test; folate in red cells is another specimen |
| sodium | `2951-2` | `SCnc` | mmol/L | The only one measured. `51419-0` is a value corrected for glucose (Q3926) |
| potassium | `2823-3` | `SCnc` | mmol/L | The only one. `86919-8` is a goal, not a measurement |
| zinc | `5763-8` | `MCnc` | ug/mL | The only one in mass |
| IGF-1 | `2484-4` | `MCnc` | ng/mL | The only one in mass, apart from the one for a baseline sample (`49850-1`), which the name does not ask for, as for creatinine (Q3926). `73561-3` is a Z-score |

**Left out**

| Analyte | Codes that fit equally | What differs | Question |
|---|---|---|---|
| insulin | `20448-7`, `27873-9`, `30363-6`, `6901-3`, `89324-8` | fasting, free, intact | Q3924 |
| AST | `1920-8`, `30239-8`, `88112-8` | method (added P-5'-P) | Q3847 |
| bilirubin | `1975-2`, `1968-7`, `1971-1`, `15152-2`, `33898-8` | total, direct, indirect, conjugated, conjugated and unconjugated together | Q3922 |
| albumin | `1751-7`, `61151-7`, `61152-5`, `2862-1`, `101198-0`, `103577-3` | method | Q3847 |
| urea | `3091-6`, `3094-0` | urea, or urea nitrogen (BUN) | Q3923 |
| homocysteine | `13965-9`, `72500-2` | fasting | Q3924 |
| calcium | `17861-6`, `17863-2`, `17864-0`, `46099-8`, `34907-6` and others | total or ionized, correction, method | Q3922 |
| magnesium | `19123-9`, `32698-3` | total or ionized | Q3922 |
| T4 | `3026-2`, `3024-7`, `6892-4`, `83119-8`, `83122-2` | total or free, method | Q3922, Q3847 |
| T3 | `3053-6`, `3051-0`, `29239-1`, `3054-4`, `83124-8`, `83127-1` | total, free or "true", method | Q3922, Q3847 |
| estradiol | `2243-4`, `35384-7`, `83096-8`, `2240-0`, `13884-2` | total, free or bioavailable, method | Q3922, Q3847 |
| PSA | `2857-1`, `10886-0`, `83112-3`, `35741-8`, `83113-1`, `33667-7` | total, free or protein bound, method | Q3922, Q3847 |

No invented person of the demo has a result for any of these 23 analytes.

**All the candidates**, as above. Ratios, fractions in percent, panels, scores, goals and antibodies
are not candidates and are not listed; nor are the parts of alkaline phosphatase:

- **insulin** (15; 1 more in other blood specimens): `20448-7` Insulin SerPl-aCnc (u[IU]/mL); `3695-4` Insulin SerPl-mCnc (ug/L); `27873-9` Insulin p fast SerPl-aCnc (u[IU]/mL); `56482-3` Insulin BS SerPl-aCnc (u[IU]/mL); `6901-3` Insulin Free SerPl-aCnc (u[IU]/mL); `1570-1` Insulin BS SerPl-mCnc (ug/L); `14796-7` Insulin SerPl-sCnc (pmol/L); `30363-6` Insulin p 12h fast SerPl-aCnc (u[IU]/mL); `1573-5` Insulin p 12h fast SerPl-mCnc (ug/L); `43942-2` Insulin Free SerPl-mCnc (ug/L); `59179-2` Insulin p fast SerPl-sCnc (pmol/L); `89324-8` Insulin intact Ser LC/MS/MS-aCnc (u[IU]/mL); `14293-5` Insulin BS SerPl-sCnc (pmol/L); `25447-4` Insulin Free SerPl-sCnc (pmol/L); `34156-0` Insulin Bnd SerPl-aCnc (u[IU]/mL)
- **Lp(a)** (2; 1 more in other blood specimens): `10835-7` LPa SerPl-mCnc (mg/dL); `43583-4` LPa SerPl-sCnc (nmol/L)
- **AST** (3; 3 more in other blood specimens): `1920-8` AST SerPl-cCnc (U/L); `30239-8` AST SerPl w P-5'-P-cCnc (U/L); `88112-8` AST SerPl w/o P-5'-P-cCnc (U/L)
- **GGT** (1; 1 more in other blood specimens): `2324-2` GGT SerPl-cCnc (U/L)
- **bilirubin** (12; 12 more in other blood specimens): `1975-2` Bilirub SerPl-mCnc (mg/dL); `1968-7` Bilirub Direct SerPl-mCnc (mg/dL); `1971-1` Bilirub Indirect SerPl-mCnc (mg/dL); `15152-2` Bilirub Conj SerPl-mCnc (mg/dL); `33898-8` Bilirub Conj+Unconj SerPl-mCnc (mg/dL); `14631-6` Bilirub SerPl-sCnc (umol/L); `14629-0` Bilirub Direct SerPl-sCnc (umol/L); `14630-8` Bilirub Indirect SerPl-sCnc (umol/L); `1970-3` Bilirub Delta SerPl-mCnc (mg/dL); `29760-6` Bilirub Conj SerPl-sCnc (umol/L); `22665-4` Bilirub Delta SerPl-sCnc (umol/L); `33899-6` Bilirub Conj+Unconj SerPl-sCnc (umol/L)
- **alkaline phosphatase** (1; 3 more in other blood specimens): `6768-6` ALP SerPl-cCnc (U/L)
- **albumin** (9; 2 more in other blood specimens): `1751-7` Albumin SerPl-mCnc (g/dL); `61151-7` Albumin SerPl BCG-mCnc (g/dL); `61152-5` Albumin SerPl BCP-mCnc (g/dL); `2862-1` Albumin SerPl Elph-mCnc (g/dL); `54347-0` Albumin SerPl-sCnc (umol/L); `101198-0` Albumin SerPl Neph-mCnc (mg/dL;mg/L); `103577-3` Albumin Ser IA-mCnc (mg/dL); `62234-0` Albumin SerPl BCP-sCnc (umol/L); `62235-7` Albumin SerPl BCG-sCnc (umol/L)
- **cystatin C** (1; 0 more in other blood specimens): `33863-2` Cystatin C SerPl-mCnc (mg/L)
- **urea** (4; 11 more in other blood specimens): `3094-0` BUN SerPl-mCnc (mg/dL); `3091-6` Urea SerPl-mCnc (mg/dL); `14937-7` BUN SerPl-sCnc (mmol/L); `22664-7` Urea SerPl-sCnc (mmol/L)
- **uric acid** (2; 1 more in other blood specimens): `3084-1` Urate SerPl-mCnc (mg/dL); `14933-6` Urate SerPl-sCnc (umol/L)
- **iron** (2; 0 more in other blood specimens): `2498-4` Iron SerPl-mCnc (ug/dL); `14798-3` Iron SerPl-sCnc (umol/L)
- **homocysteine** (3; 1 more in other blood specimens): `13965-9` Hcys SerPl-sCnc (umol/L); `2428-1` Hcys SerPl-mCnc; `72500-2` Hcys p fast SerPl-sCnc (umol/L)
- **folate** (2; 4 more in other blood specimens): `2284-8` Folate SerPl-mCnc (ng/mL); `14732-2` Folate SerPl-sCnc (nmol/L)
- **sodium** (2; 8 more in other blood specimens): `2951-2` Sodium SerPl-sCnc (mmol/L); `51419-0` Sodium Glucose cor SerPl-sCnc (mmol/L)
- **potassium** (1; 9 more in other blood specimens): `2823-3` Potassium SerPl-sCnc (mmol/L)
- **calcium** (15; 26 more in other blood specimens): `17861-6` Calcium SerPl-mCnc (mg/dL); `12180-6` Ca-I SerPl ISE-sCnc (mmol/L); `2000-8` Calcium SerPl-sCnc (mmol/L); `1995-0` Ca-I SerPl-sCnc (mmol/L); `19072-8` Ca-I adj pH7.4 SerPl-sCnc (mmol/L); `17864-0` Ca-I SerPl ISE-mCnc (mg/dL); `46099-8` Calcium Album cor SerPl-mCnc (mg/dL); `17863-2` Ca-I SerPl-mCnc (mg/dL); `29265-6` Calcium Album cor SerPl-sCnc (mmol/L); `13959-2` Ca-I SerPl Calc-sCnc (mmol/L); `57333-7` Ca-I adj pH7.4 SerPl ISE-mCnc (mg/dL); `18281-6` Calcium TP cor SerPl-sCnc (mmol/L); `34907-6` Calcium TP cor SerPl-mCnc (mg/dL); `40067-1` Calcium BS SerPl-mCnc (mg/dL); `40226-3` Calcium BS SerPl-sCnc (mmol/L)
- **magnesium** (5; 6 more in other blood specimens): `19123-9` Magnesium SerPl-mCnc (mg/dL); `2601-3` Magnesium SerPl-sCnc (mmol/L); `2600-5` Mg Ionized SerPl-sCnc (mmol/L); `32698-3` Mg Ionized SerPl-mCnc (mg/dL); `65362-6` Magnesium Album cor SerPl-sCnc (mmol/L)
- **zinc** (2; 3 more in other blood specimens): `5763-8` Zinc SerPl-mCnc (ug/mL); `14955-9` Zinc SerPl-sCnc (umol/L)
- **T4** (13; 7 more in other blood specimens): `3024-7` T4 Free SerPl-mCnc (ng/dL); `3026-2` T4 SerPl-mCnc (ug/dL); `6892-4` T4 Free SerPl Dialy-mCnc (ng/dL); `14920-3` T4 Free SerPl-sCnc (pmol/L); `14921-1` T4 SerPl-sCnc (nmol/L); `27891-1` T4 BS SerPl-mCnc (ug/dL); `27987-7` T4 Free BS SerPl-aCnc (m[IU]/L); `58838-4` T4 Free BS SerPl-mCnc (ng/dL); `70217-5` T4 Free SerPl Dialy-sCnc (pmol/L); `83119-8` T4 SerPl IA-mCnc (ug/L); `83120-6` T4 SerPl IA-sCnc (nmol/L); `83121-4` T4 Free SerPl IA-sCnc (pmol/L); `83122-2` T4 Free SerPl IA-mCnc (pg/mL)
- **T3** (11; 0 more in other blood specimens): `3051-0` T3Free SerPl-mCnc (pg/mL); `3053-6` T3 SerPl-mCnc (ng/dL); `29239-1` T3Free SerPl Dialy-mCnc (pg/dL); `14928-6` T3Free SerPl-sCnc (pmol/L); `14930-2` T3 SerPl-sCnc (nmol/L); `3054-4` T3True SerPl-mCnc (pg/mL); `83127-1` T3Free SerPl IA-mCnc (pg/mL); `83125-5` T3 SerPl IA-sCnc (nmol/mL); `58840-0` T3Free BS SerPl-mCnc (pg/mL); `83124-8` T3 SerPl IA-mCnc (ng/mL); `83126-3` T3Free SerPl IA-sCnc (pmol/L)
- **estradiol** (11; 0 more in other blood specimens): `2243-4` Estradiol SerPl-mCnc (pg/mL); `35384-7` Estradiol SerPl HS-mCnc (pg/mL); `83096-8` Estradiol SerPl IA-mCnc (pg/mL); `2240-0` Estradiol Free SerPl-mCnc (pg/mL); `14715-7` Estradiol SerPl-sCnc (pmol/L); `13884-2` Estradiol Bioavail SerPl-mCnc (pg/mL); `58485-4` Estradiol BS SerPl HS-mCnc (pg/mL); `24414-5` Estradiol BS SerPl-mCnc (pg/mL); `55476-6` Estradiol BS SerPl-sCnc (pmol/L); `72873-3` Estradiol SerPl HS-sCnc (pmol/L); `83097-6` Estradiol SerPl IA-sCnc (pmol/L)
- **IGF-1** (4; 2 more in other blood specimens): `2484-4` IGF-I SerPl-mCnc (ng/mL); `38492-5` IGF-I SerPl-aCnc ([IU]/mL); `49850-1` IGF-I BS SerPl-mCnc (ug/L); `29775-4` IGF-I SerPl-sCnc (nmol/L)
- **PSA** (10; 0 more in other blood specimens): `2857-1` PSA SerPl-mCnc (ng/mL); `10886-0` PSA Free SerPl-mCnc (ng/mL); `83112-3` PSA SerPl IA-mCnc (ng/mL); `35741-8` PSA SerPl DL<=0.01 ng/mL-mCnc (ug/L); `19195-7` PSA SerPl-aCnc ([IU]/L); `19201-3` PSA Free SerPl-aCnc ([IU]/L); `83113-1` PSA Free SerPl IA-mCnc (ng/mL); `33667-7` Complexed PSA SerPl-mCnc (ng/mL); `19197-3` PSA SerPl-sCnc (umol/L); `19203-9` PSA Free SerPl-sCnc (umol/L)

**Not examined yet** (part 2b): HOMA-IR, eGFR, urine albumin/creatinine, weight, waist, resting pulse.

## The LOINC notice

This material contains content from LOINC (http://loinc.org). LOINC is copyright © Regenstrief
Institute, Inc. and the Logical Observation Identifiers Names and Codes (LOINC) Committee and is
available at no cost under the license at http://loinc.org/license. LOINC® is a registered United
States trademark of Regenstrief Institute, Inc.

(Notice of section 10 of `LoincLicense_5.8.txt`, the licence file of the release.)

## The catalog that was read

- Source: Evipedia, <https://evipedia.ai/>, read with `manage.py import_evipedia` on 2026-12-31 at
  20:50 UTC, into a temporary SQLite database outside the repository. The texts are not committed.
- 949 entries, all live. Content hash of the release:
  `e231574b21a72e2abd5d7d8f97c30e263244f26cf950b56a594e29baf40ebf86`.
- Then `manage.py link_substances --offline` gave a substance to 798 entries.
- LOINC was not imported in that database, and no biomarker was stored.

## Result

| | Number |
|---|---|
| Indicators | 40 |
| Indicators without analytes | 2 |
| Analytes named by the design | 44 |
| Analytes without a verified code, before task 0.2 | 44 |
| The same after part 1 of task 0.2 | 40 |
| The same after part 2a of task 0.2 | 29 |
| … of which left out with a reason | 23 |
| … of which not examined yet | 6 |
| Substances | 51 |
| Substances with a live entry | 50 |
| … of which linked to a substance | 49 |
| … of which of another kind, not linkable | 1 |
| Substances without an entry | 1 |
| Substances without a rule | 51 |

### Names that need a decision

| Name | What was found | Question |
|---|---|---|
| collagen | No slug. No entry has the name "Collagen". `collagen_hydrolysate`, `undenatured_type_ii_collagen` and `gelatin` are different products | Q3549 |
| testosterone | `male_hrt`, which gives "Testosterone" among its names. It is a procedure, so it cannot be linked until task 6.1 | Q2855 |
| statins, PCSK9 inhibitors, estrogens | `statins`, `pcsk9_inhibitors`, `estrogen`: entries of a group. No member is inferred | Q2854, Q3551 |
| finasteride | Two entries have this main name. `finasteride` was taken, not `finasteride_hair` | Q3550 |
| blood count | The design names no analyte | Q3547 |
| blood pressure | The design names no analyte | Q3548 |

The other slugs are the entry with that main name, or with that name among its other names (for
example NR is `nicotinamide_riboside`, psyllium is `psyllium_seed_husks`).

## The report as printed

Command: `backend/.venv/bin/python backend/manage.py seed_reference`, on that database, on
2026-12-31, before task 0.2. A second run printed the same lines. The lines about the seed files are
left out. Since part 2a of task 0.2 (2027-01-01) the line of the analytes counts 29 and gives the
reason of each: `not examined yet` for the 6 of part 2b.

```text
first set: 40 indicators, 51 substances
first slice: 8 (testosterone; rapamycin; metformin; statins; creatine; omega-3; vitamin D; berberine)
indicators without analytes: 2 (blood count: Design section 2 names no analyte for the blood count (Q3547); blood pressure: Design section 2 names no analyte for the blood pressure (Q3548))
analytes without a verified code: 44 (HbA1c; glucose; insulin; HOMA-IR; LDL; HDL; triglycerides; ApoB; Lp(a); ALT; AST; GGT; bilirubin; alkaline phosphatase; albumin; creatinine; eGFR; cystatin C; urea; urine albumin/creatinine; uric acid; ferritin; iron; high-sensitivity CRP; homocysteine; B12; folate; vitamin D; sodium; potassium; calcium; magnesium; zinc; TSH; T4; T3; testosterone; estradiol; IGF-1; PSA; CK; weight; waist; resting pulse)
substances without a catalog entry: 1 (collagen: No entry is named collagen, and collagen_hydrolysate, undenatured_type_ii_collagen and gelatin are different products (Q3549))
substances whose entry is not live in this catalog: 0
substances whose entry is of another kind and cannot be linked: 1 (testosterone: male_hrt is procedure)
substances whose entry is not linked: 0
substances without a rule: 51 (testosterone; rapamycin; metformin; acarbose; statins; ezetimibe; PCSK9 inhibitors; empagliflozin; semaglutide; tirzepatide; tadalafil; telmisartan; low-dose aspirin; low-dose naltrexone; finasteride; levothyroxine; estrogens; DHEA; BPC-157; TB-500; thymosin alpha-1; GHK-Cu; CJC-1295; ipamorelin; tesamorelin; epitalon; MOTS-c; retatrutide; creatine; omega-3; vitamin D; vitamin K2; magnesium; zinc; iron; B12; folate; NMN; NR; CoQ10; taurine; glycine; NAC; berberine; curcumin; melatonin; ashwagandha; collagen; spermidine; urolithin A; psyllium)
```

The command now runs at each start of staging. What it prints there has not been read yet.

## What the report does not say yet

- **Rules**: no table holds them before task b1 of M05, so every substance is without a rule.
- **Ranges, thresholds, texts, contested rows** (design 7): they come with tasks 0.0 part 2 to 0.5.

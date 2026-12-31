You are helping to build an open catalog of the values that a laboratory result is compared with. Your answer will be checked by a program and by people. A wrong number does harm; an honest "not found" is useful.

MARKER: {{marker}} (LOINC {{loinc}}), adults.

Find what authoritative sources say, in five separate kinds. Do not mix them:
1. reference_interval: the central 95% of healthy people, by sex and age.
2. decision_limit: from which value a medical body names a disease or asks for an action.
3. optimal: the value that a medical society sets as a goal, that a study links to the lowest risk, or that a named expert states. There can be several that disagree: give them all.
4. context_limit: another limit or goal for who has a disease or takes a medicine, hormone, peptide or supplement.
5. context_effect: a disease, medicine or supplement that moves the value or disturbs the measurement, without a new limit.

REGIONS: search the United States (US), the European Union or European societies (EU) and China (CN) one by one. International bodies are INT. Do not use the standard of another single country. If two regions differ, give both rows. If a region has nothing, say so in "not_found".

WHERE TO LOOK, if you can search the web. Do at least one search for each region before you write "not found", and open the pages:
- CN: search in Chinese. The National Health Commission (国家卫生健康委员会) publishes standards "WS/T" with 参考区间; Chinese medical societies publish 指南 and 专家共识.
- EU: multicentre studies of common reference intervals in several European countries, European societies and federations, EMA, EFSA.
- US: NIH, CDC and its survey NHANES, FDA labels, medical societies; for the interval in use, a large reference laboratory, named as such.
- Files in PDF count. If you cannot open one, give its address and put the row in "unsourced".

SEX AND AGE: one row for each group that the source separates. Do not invent groups.

SITUATIONS to look for, at least: {{situations}}. Add others only if a source states them.

RULES
- Every row needs a source that exists: title, organisation or authors, year, web address, and a quotation copied word for word that contains the numbers.
- Copy numbers and units as the source writes them. Do not convert, round or average.
- If you know a number but cannot name and quote its source, do not write the row: put it in "unsourced".
- Prefer the current version of a guideline. If you quote an old one, say it in "note".
- For a named expert take only that person's own words, book or site.
- Commercial lists without a method are not sources.
- Do not give advice to a person.
- "searched": true only if you really opened the page in this session. If you answer from memory, write false.

Answer with one JSON object and nothing else:
{
 "marker": "{{key}}",
 "rows": [
  {"kind": "", "region": "US|EU|CN|INT", "sex": "any|male|female", "age_from": null, "age_to": null,
   "situation": {"type": "none|condition|medicine|supplement|state|method", "name": ""},
   "low": null, "high": null, "unit": "",
   "said_by": "", "source_title": "", "year": null, "url": "", "quote": "", "searched": false, "note": ""}
 ],
 "not_found": [{"kind": "", "region": "", "what": ""}],
 "unsourced": [{"what": "", "why": ""}],
 "disagreements": [""]
}
Numbers in "low" and "high" are text, for example "0.40". An open side is null. "context_effect" rows have both null and the effect in "note".

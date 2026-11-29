# [review] Residual medium findings on x02-c2a-register-terminologies-licence-terms

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 439,
  "severity": "medium",
  "claim": "Q355 says the Q7 default \"not bundled\" still stands, but Fabio answered Q7 on 2026-11-24 with a different, conditional decision, so the new question misstates the owner's recorded decision.",
  "fix": "Rewrite the Q355 default to cite the Q7 answer at docs/QUESTIONS.md:95: the GPS is not bundled yet, pending the licence check Fabio asked for (\"Bundle GPS where the licence allows\"). Then ask what remains open: do the quoted CC BY-ND 4.0 terms and the \"register your use\" line satisfy \"where the licence allows\" for committing or shipping the GPS file, and who registers the use. Draw no conclusion about permission.",
  "confirmed": true,
  "reason": "Read docs/QUESTIONS.md:90 (Q7 default \"not bundled\"), :95 (answer: \"Bundle GPS where the licence allows, support bring-your-own SNOMED, cross-refs only\") and :439 (Q355: \"no conclusion; the Q7 default stays (not bundled)\" and \"Does Fabio want the GPS decided in a scan\"). The Q7 default was superseded by the answer. openspec/changes/m01-terminology-reference-data/proposal.md:35 and tasks.md:39 record the same conditional decision. Q355 misstates the standing position."
 },
 {
  "file": "data/landscape/entries/register-reference-data/rxnorm.json",
  "line": 20,
  "severity": "medium",
  "claim": "The RxNorm entry quotes the permission to distribute public-domain data but drops the republishing condition from the same NLM page, and no question records it either.",
  "fix": "Add a new reserved question (Q358) that quotes word for word, from https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html, the \"Users who republish or redistribute the data ... agree to\" passage and the full Source Restriction Level sentence, and references Q105. Keep the existing `data_openness` quote unchanged: it is contiguous on the page.",
  "confirmed": true,
  "reason": "Confirmed in part. Fetched the NLM terms page with WebFetch on 2026-11-29 (the tool returned content; it does not report an HTTP status). Under \"General Terms and Conditions\" the page has \"Users who republish or redistribute the data (services, ... or raw data) agree to:\" followed by \"maintain the most current version of all distributed data, or\" making known that the data \"do not reflect the most current/accurate data available from NLM\". Neither rxnorm.json (read in full) nor Q351\u2013Q357 (docs/QUESTIONS.md:435-441) nor Q105 (:300) holds this condition, yet Q352 (:436) says such conditions \"are in the questions below\". The task requires redistribution terms to be quoted where the page states them. The secondary point is rejected: the sentence ending \"NLM be given appropriate acknowledgement.\" is immediately followed on the page by \"The full RxNorm dataset includes proprietary data from...\", so the quote at line 20 is contiguous word-for-word text; it only stops before \"with a specific Source Restriction Level (SRL) category\"."
 }
]

# [review] Residual medium findings on x05-a2c-full-thread-crawl-and-credited-sources

Labels: autodev

[
 {
  "file": "docs/QUESTIONS.md",
  "line": 917,
  "severity": "medium",
  "claim": "The task said to stop and ship nothing that depends on the endpoint if it could not be verified. The crawler still ships an anonymous query-string request to /t/<id>/posts.json, which the cited OpenAPI document does not support, and the local snapshot check was never done. a2c is marked [x] anyway, and the README presents the endpoint as verified.",
  "fix": "Leave a2c unchecked. Either put chunk fetching behind an explicit opt-in or remove it until the operator's recrawl shows HTTP 200 for an anonymous query-string request and gives the stream/posts key counts from a local snapshot. Reword the README so it says the request form is unverified (Q2520) instead of citing openapi.json as its source.",
  "confirmed": true,
  "reason": "Read docs/QUESTIONS.md:917. Q2520 says the OpenAPI document lists post_ids[] as a request body and Api-Key/Api-Username as required headers, while the crawler sends post_ids[] in the query string with no key. It also says the local snapshot field counts were 'Not verified'. So both checks the task asked for failed, and the task text says to 'stop, record a question and ship nothing that depends on it'. tools/crawl/crawl.py:270-285 still builds and fetches the chunk URLs with urlencode([(\"post_ids[]\", i)...]) and no key. docs/QUESTIONS.md:667 (Q970 finding 4) only says long threads 'need' that endpoint, marked 'follow-up only'. It records no anonymous request that was actually tested. tools/crawl/README.md:11 says 'endpoint and fields from https://docs.discourse.org/openapi.json'. openspec/changes/x05-product-walkthrough/tasks.md has '- [x] a2c'."
 }
]

# [review] Residual medium findings on m03-tgl4-product-label-pages

Labels: autodev

[
 {
  "file": "frontend/src/app/products/ProductCard.tsx",
  "line": 76,
  "severity": "medium",
  "claim": "When a write succeeds but the reload after it fails, the page drops the confirmation and shows only 'Could not load your products'. The user is not told the change was saved and may repeat it.",
  "fix": "In page.tsx `load`, keep the last `ready` data when a reload fails and switch to `error` only on the first load. Have `reload` report failure, and announce the done sentence plus a 'Saved, but the list could not be refreshed' sentence in the action's Notice. Add a test where the POST answers 201 and the next GET answers 500.",
  "confirmed": true,
  "reason": "I read page.tsx and ProductCard.tsx but did not run any tests. `act` in ProductCard.tsx awaits `reload()` at line 76 and then calls `notice.say(done)` at line 77. `reload` is page.tsx `load`, which calls `setLoaded({state:\"error\"})` on any failed fetch at lines 37 and 39. That removes the `ready` subtree (ProductForm, every ProductCard and their Notice regions), so the announcement lands in an unmounted component. The user then sees only `t.loadError` even though the write was stored. A retried 'Add product' would POST again and create a duplicate. I did not re-read ProductForm.tsx. The same pattern in its onAdded path is taken from the finding's evidence, so the finding stands on page.tsx and ProductCard.tsx alone. The finding cites line 74, but the relevant lines are 76-77."
 }
]

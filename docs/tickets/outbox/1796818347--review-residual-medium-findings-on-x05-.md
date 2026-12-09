# [review] Residual medium findings on x05-b2-demo-stub-helper-inventory-dataset-check

Labels: autodev

[
 {
  "file": "tools/demo/check_dataset.py",
  "line": 38,
  "severity": "medium",
  "claim": "The dataset check rejects any non-array JSON file under the dataset dir, so a corpus-level provenance file (date window, queries, post count) cannot be kept there.",
  "fix": "Accept a named corpus manifest (e.g. corpus.json, or an object with a `corpus` key) and still check it for e-mail, avatar and removals text. Skip the per-record post_url/snapshot_hash check for it. Add a test that a clean manifest passes.",
  "confirmed": true,
  "reason": "The spec at spec.md:22 requires corpus-level provenance. check_dataset.py:37-39 raises ValueError on any top-level non-list, and line 88 fails any file that is not .json/.jsonl. So every file under data/demo/ is treated as records. A conforming dataset with a corpus manifest in that dir therefore fails the gate. The spec does not say where the corpus record lives, so the severity is moderate."
 }
]

# [review] Residual medium findings on x05-a3b-lab-records-loinc-ucum-provenance

Labels: autodev

[
 {
  "file": "backend/demo/tests/test_extract.py",
  "line": 183,
  "severity": "medium",
  "claim": "Two tests (lines 183 and 247) carry the tag `data-beyond-the-pseudonym-in-the-demo-dataset`, but neither exercises that scenario. The trace matrix therefore counts it as covered when it isn't.",
  "fix": "Retag the tamper test (line 184) and the unit/property test (line 248) under the 'Extracted lab values are coded and attributed' scenarios, or add new scenarios for them. Keep the data-beyond tag only on a test that runs check_dataset on an e-mail, avatar or provenance-less record and asserts the check fails.",
  "confirmed": true,
  "reason": "I read test_extract.py and spec.md. The spec scenario (spec.md:24-26) requires the demo check to fail when a file holds an e-mail, an avatar URL, or a record with no post URL and snapshot hash. The test at line 184 only asserts that a hash-mismatched snapshot yields no record and that REASON_HASH_MISMATCH is counted. The test at line 248 only asserts the unit/property skip. Neither calls check_dataset or asserts a failure. The only test that runs check_dataset (line 139) asserts it passes and is tagged record-carries-provenance. So the data-beyond scenario has no test that actually covers it. I did not run the trace matrix."
 }
]

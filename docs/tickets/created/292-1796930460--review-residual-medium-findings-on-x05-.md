# [review] Residual medium findings on x05-a3c2-distributions-corpus-provenance

Labels: autodev

[
 {
  "file": "tools/demo/check_dataset.py",
  "line": 45,
  "severity": "medium",
  "claim": "The distributions branch of check_dataset has no test, and a malformed distributions file (non-int n, non-list analytes) crashes the checker with a TypeError instead of reporting the file.",
  "fix": "Validate that analytes/therapies are lists and n is an int before comparing. Add tests for a valid file, a missing corpus block, n=0 and a non-int n.",
  "confirmed": true,
  "reason": "Read check_dataset.py:39-47 and 106-111. `e.get(\"n\", 0) >= 1` raises TypeError for a string n, and unpacking a non-list raises TypeError. check_file only catches ValueError, so the crash would escape. grep for 'distributions' in backend/tests/test_demo_stubs.py and the demo extract tests found nothing, so the branch is untested. This branch was added in commit 1e41463."
 }
]

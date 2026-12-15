# [review] Residual medium findings on m03-tgl1-protocol-pages-read-only

Labels: autodev

[
 {
  "file": "frontend/src/lib/protocols.ts",
  "line": 106,
  "severity": "medium",
  "claim": "refusalOf drops the field name from a DRF 400 body. The user sees the fragment 'is required: a version number.' with no mention of which version number is wrong.",
  "fix": "Include the key in the message, or map from/to to plain-language wording. Change the test fixture to the real DRF shape { to: [\"is required: a version number.\"] }.",
  "confirmed": true,
  "reason": "backend/protocols/views.py:197 raises ValidationError({name: \"is required: a version number.\"}), so the 400 body is {\"to\": [\"is required: a version number.\"]}. refusalOf (protocols.ts:102-109) returns only value[0], so the key is lost. The message is a fragment that does not say whether from or to is at fault. I did not open the test file. The finding's claim about its fixture shape is unchecked."
 }
]

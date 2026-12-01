# [review] Residual medium findings on x04-b3-portability-gate

Labels: autodev

[
 {
  "file": "tools/portability/check.py",
  "line": 46,
  "severity": "medium",
  "claim": "The compose service regex only matches bare two-space-indented keys with nothing but a comment after the colon. Flow-style, anchored and quoted services, and files indented another way, go undetected, so the gate passes when a service is added.",
  "fix": "Detect the indent of the first key under `services:`. Accept optional quotes around the key and any text after the colon. Exit 2 when `services:` is present but no service is parsed, or when flow style (`services: {`) is used. Add tests for these forms.",
  "confirmed": true,
  "reason": "Read check.py:46 and compose_services (lines 175-186). The regex `^  ([A-Za-z0-9._-]+):\\s*(#.*)?$` rejects `  redis: {image: redis}`, `  cache: &c`, `  \"redis\":` and any 4-space-indented key. compose_services then returns an empty set for those lines, and scan_compose reports no new service. Nothing raises GateError when `services:` is present but nothing parses. This is a real bypass of the gate's stated purpose of never passing silently. Both findings are duplicates of this one defect; I did not run the regex."
 }
]
